// Fixed driver. The only input is one JSON argument; no part of it is evaluated as code.
//
// Measured on Safari 26.3: a tab made together with its URL stays empty, and `make document`
// with a URL did not load while pinned tabs were present. So a page is opened as an empty tab
// whose URL is set afterwards. Pinned tabs appear in every window, so a position alone never
// names a tab: a reference carries a mark of the URL.

function mark(url) { // FNV-1a, to notice that another page sits at a position
  let h = 0x811c9dc5
  for (let i = 0; i < url.length; i++) h = Math.imul(h ^ url.charCodeAt(i), 0x01000193)
  return ('0000000' + (h >>> 0).toString(16)).slice(-8)
}

// One process serves many requests, one JSON line each: starting a script process and
// connecting to Safari costs about a quarter of a second every time.
function run(argv) {
  if (argv[0] !== '--serve') return handle(JSON.parse(argv[0]))
  ObjC.import('Foundation')
  const input = $.NSFileHandle.fileHandleWithStandardInput
  const output = $.NSFileHandle.fileHandleWithStandardOutput
  let buffer = ''
  for (;;) {
    const data = input.availableData
    // length arrives as a string; comparing it strictly with 0 would spin at end of input.
    if (Number(data.length) === 0) return
    buffer += $.NSString.alloc.initWithDataEncoding(data, $.NSUTF8StringEncoding).js
    let end
    while ((end = buffer.indexOf('\n')) >= 0) {
      const line = buffer.slice(0, end)
      buffer = buffer.slice(end + 1)
      const answer = handle(JSON.parse(line)) + '\n'
      output.writeData($(answer).dataUsingEncoding($.NSUTF8StringEncoding))
    }
  }
}

function handle(q) {
  const reply = v => JSON.stringify(v)
  const refuse = (error, more) => reply(Object.assign({accepted: false, error: error}, more || {}))
  let changing = false
  try {
    const S = Application('Safari')
    if (!S.running()) {
      if (q.operation !== 'open') return refuse('app_not_running')
      S.launch()
      for (let i = 0; i < 100 && !S.running(); i++) delay(0.05)
    }
    // Front to back. Closed windows linger without tabs; other window kinds have none.
    const listing = () => {
      const found = []
      S.windows.id().forEach(id => {
        const w = S.windows.byId(id)
        let urls, names, current
        try {
          urls = w.tabs.url(); names = w.tabs.name()
          if (!urls.length) return
          current = w.currentTab.index()
        } catch (e) { return }
        urls.forEach((u, i) => found.push({window: id, index: i + 1, url: u || '',
          title: names[i] || '', current: i + 1 === current,
          tab: 'w' + id + ':' + (i + 1) + ':' + mark(u || '')}))
      })
      return found
    }
    const brief = t => ({tab: t.tab, title: t.title.slice(0, 200), url: t.url.slice(0, 500),
                         current: t.current})
    const matching = (all, text) => {
      const low = text.toLowerCase()
      return all.filter(t => t.title.toLowerCase().includes(low) ||
                             t.url.toLowerCase().includes(low))
    }
    // "front", a reference, the exact URL, the exact title, else a part of one of them.
    const resolve = (all, text) => {
      let hits
      const ref = /^w(\d+):(\d+):([0-9a-f]{8})$/.exec(text)
      if (text === 'front') {
        hits = all.filter(t => t.window === (all[0] || {}).window && t.current)
      } else if (ref) {
        const same = all.filter(t => t.window === Number(ref[1]) && t.tab.endsWith(':' + ref[3]))
        const here = same.filter(t => t.index === Number(ref[2]))
        hits = here.length ? here : same
      } else {
        hits = all.filter(t => t.url === text)
        if (!hits.length) hits = all.filter(t => t.title === text)
        if (!hits.length) hits = matching(all, text)
        // The same page at the same place in several windows is one pinned tab.
        if (hits.length > 1 && hits.every(t => t.url === hits[0].url && t.index === hits[0].index)) {
          hits = [hits[0]]
        }
      }
      return hits
    }
    const element = t => S.windows.byId(t.window).tabs[t.index - 1]
    // Loaded: the tab shows a source, and after a navigation not the one from before.
    const settle = (tab, before) => {
      const start = Date.now()
      while (Date.now() - start < q.wait_ms) {
        const url = tab.url()
        if (url) {
          const source = tab.source()
          if (source && (!before || source !== before.source)) return true
        }
        delay(0.03)
      }
      return false
    }
    const after = (window, index, loaded) => {
      const t = listing().find(x => x.window === window && x.index === index)
      if (!t) return refuse('tab_gone_after_change', {changed: true})
      return reply({accepted: true, value: Object.assign(brief(t), {loaded: loaded}),
                    verification: loaded ? 'page_readback' : 'not_confirmed'})
    }

    const all = listing()
    if (q.operation === 'tabs') return reply({accepted: true, value: all.map(brief)})
    if (q.operation === 'find') {
      return reply({accepted: true, value: matching(all, q.values.query).map(brief)})
    }
    if (q.operation === 'open') {
      changing = true
      if (!all.length) {
        S.Document().make()
        for (let i = 0; i < 100 && !listing().length; i++) delay(0.05)
      }
      const front = (listing()[0] || {}).window
      if (front === undefined) return refuse('no_window', {changed: true})
      const w = S.windows.byId(front)
      const count = w.tabs.length
      w.tabs.push(S.Tab())
      const tab = w.tabs[count]
      if (w.tabs.length !== count + 1 || tab.url()) return refuse('new_tab_not_found', {changed: true})
      tab.url = q.values.url
      w.currentTab = tab // shown in Safari; Safari itself is not brought to the front
      return after(front, count + 1, settle(tab))
    }

    const hits = resolve(all, q.values.tab)
    if (!hits.length) return refuse('target_missing')
    if (hits.length > 1) return refuse('ambiguous_target', {choices: hits.slice(0, 20).map(brief)})
    const t = hits[0], tab = element(t)
    // The list may be stale by the time of the act.
    if ((tab.url() || '') !== t.url) return refuse('target_moved')

    if (q.operation === 'read') {
      const text = tab.text() || ''
      return reply({accepted: true, value: Object.assign(brief(t),
        {text: text.slice(0, q.limit), truncated: text.length > q.limit})})
    }
    changing = true
    if (q.operation === 'navigate') {
      const before = t.url === q.values.url ? null : {source: tab.source() || ''}
      tab.url = q.values.url
      return after(t.window, t.index, settle(tab, before))
    }
    if (q.operation === 'select') {
      const w = S.windows.byId(t.window)
      w.currentTab = tab
      const ok = w.currentTab.index() === t.index
      return reply({accepted: true, value: brief(Object.assign({}, t, {current: ok})),
                    verification: ok ? 'readback' : 'not_confirmed'})
    }
    if (q.operation === 'close') {
      const same = list => list.filter(x => x.url === t.url && x.window === t.window).length
      const had = same(all)
      tab.close()
      delay(0.05)
      const gone = same(listing()) === had - 1
      return reply({accepted: true, value: {closed: brief(t)},
                    verification: gone ? 'absent' : 'not_confirmed'})
    }
    return refuse('unknown_operation')
  } catch (e) {
    // -1743: the user has not allowed automation of Safari.
    if (e.errorNumber === -1743) return refuse('automation_not_allowed')
    return refuse('safari_error', {changed: changing})
  }
}
