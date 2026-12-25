// Fixed driver. The only input is one JSON object per line; no part of it is evaluated as code.
// Notes.app through Apple events: names instead of ids, one call per action, read back here.

const TRASH = ['Recently Deleted', 'Zuletzt gelöscht']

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

// Text to the HTML Notes keeps: one block per line, spaces and tabs as typed.
function html(text) {
  return text.split('\n').map(line => {
    if (!line) return '<div><br></div>'
    const safe = line.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/\t/g, '    ').replace(/  /g, ' &nbsp;').replace(/^ /, '&nbsp;')
    return '<div>' + safe + '</div>'
  }).join('')
}

// Notes returns runs of spaces as plain spaces, which would collapse when written back.
function keepSpaces(body) {
  return body.split(/(<[^>]*>)/).map((part, i, all) => {
    if (i % 2) return part
    const text = part.replace(/  /g, ' &nbsp;')
    return /^<(div|li|br|h\d|tt|pre)\b/i.test(all[i - 1] || '') ? text.replace(/^ /, '&nbsp;') : text
  }).join('')
}

// How texts are compared: Notes uses its own spaces and line separators.
function plain(text) {
  return text.replace(/\t/g, '    ').replace(/\u00a0/g, ' ').replace(/[\u2028\u2029]/g, '\n')
    .split('\n').map(l => l.replace(/\s+$/, '')).join('\n').replace(/\n+$/, '')
}

// Notes types curly quotes and long dashes by itself; a caller usually sends the plain ones.
function fold(text) {
  return text.normalize('NFC').replace(/[\u2018\u2019\u201a\u2032\u00b4`]/g, "'")
    .replace(/[\u201c\u201d\u201e\u00ab\u00bb]/g, '"').replace(/[\u2010-\u2015\u2212]/g, '-')
    .replace(/\u2026/g, '...').replace(/\s+/g, ' ').trim().toLowerCase()
}

function handle(q) {
  const reply = v => JSON.stringify(v)
  const refuse = (error, more) => reply(Object.assign({accepted: false, error: error}, more || {}))
  const done = (value, verification) => reply(Object.assign({accepted: true, value: value},
    verification ? {verification: verification} : {}))
  let changing = false
  try {
    const N = Application('Notes')
    if (!N.running()) {
      N.launch() // in the background
      for (let i = 0; i < 100 && !N.running(); i++) delay(0.05)
    }
    const folders = () => {
      const ids = N.folders.id(), names = N.folders.name()
      return ids.map((id, i) => ({id: id, name: names[i], trash: TRASH.includes(names[i])}))
    }
    // Every note outside the trash, newest first: one bulk read per property over all
    // folders, no note is opened.
    const notes = () => {
      const list = folders()
      const ids = N.folders.notes.id(), names = N.folders.notes.name()
      const dates = N.folders.notes.modificationDate()
      const found = []
      list.forEach((f, k) => {
        if (f.trash || !ids[k]) return
        if (ids[k].length !== names[k].length || ids[k].length !== dates[k].length) {
          throw new Error('the list of notes changed while it was read')
        }
        ids[k].forEach((id, i) => found.push({note: id, title: names[k][i], folder: f.name,
          folder_id: f.id, modified: dates[k][i]}))
      })
      return found.sort((a, b) => b.modified - a.modified)
    }
    const held = text => text.length > 2000 ? {text: text.slice(0, 2000), truncated: true}
      : {text: text, truncated: false}
    const brief = n => ({note: n.note, title: n.title.slice(0, 200), folder: n.folder,
                         modified: n.modified.toISOString().slice(0, 19) + 'Z'})
    // The few notes whose name holds the text, without reading the whole list: Notes filters
    // itself. null when there are none or many, then the whole list decides.
    const named = text => {
      const list = folders()
      const ids = N.folders.notes.whose({name: {_contains: text}}).id()
      const hits = []
      list.forEach((f, k) => { if (!f.trash) (ids[k] || []).forEach(id => hits.push([f, id])) })
      if (!hits.length || hits.length > 8) return null
      return hits.map(([f, id]) => ({note: id, title: at(f.id, id).name(), folder: f.name,
        folder_id: f.id, modified: at(f.id, id).modificationDate()}))
        .sort((a, b) => b.modified - a.modified)
    }
    const titled = (all, text) => {
      const low = fold(text)
      const same = all.filter(n => n.title === text)
      const exact = same.length ? same : all.filter(n => fold(n.title) === low)
      const hits = exact.length ? exact : all.filter(n => fold(n.title).includes(low))
      if (hits.length) return hits
      // Notes cuts long titles short: compare with the whole first line of the text.
      const matching = N.notes.whose({plaintext: {_contains: text.trim().normalize('NFC')}})
      if (!matching.id().length) return []
      const ids = matching.id(), texts = matching.plaintext()
      const first = new Set(ids.filter((id, i) =>
        fold(texts[i].split('\n')[0]).includes(low)))
      return all.filter(n => first.has(n.note))
    }
    // Addressed through its folder, a note answers several times faster than through the app.
    const at = (folder, id) => N.folders.byId(folder).notes.byId(id)
    // Is this the whole title? Notes cuts long ones short, so the first line counts too.
    const whole = (n, text) => {
      const low = fold(text)
      return fold(n.title) === low ||
        fold(at(n.folder_id, n.note).plaintext().split('\n')[0]) === low
    }
    // The note an id or (part of a) title names, or the refusal to report. A change
    // needs the id or the whole title: part of one may name another note.
    const target = (text, change) => {
      let hits
      if (text.startsWith('x-coredata://')) { // ids alone say which folder holds it
        const list = folders(), ids = N.folders.notes.id()
        const k = ids.findIndex((in_folder, i) => !list[i].trash && in_folder.includes(text))
        if (k < 0) return {refusal: refuse('target_missing')}
        const object = at(list[k].id, text)
        hits = [{note: text, title: object.name(), folder: list[k].name, folder_id: list[k].id,
                 modified: object.modificationDate()}]
      } else {
        // Notes' own filter compares characters strictly: without a whole title among its
        // hits, the whole list decides.
        const quick = named(text.trim().normalize('NFC'))
        hits = quick && quick.some(n => fold(n.title) === fold(text))
          ? titled(quick, text) : titled(notes(), text)
      }
      if (!hits.length) return {refusal: refuse('target_missing')}
      if (hits.length > 1) {
        return {refusal: refuse('ambiguous_target', {choices: hits.slice(0, 20).map(brief)})}
      }
      if (change && !text.startsWith('x-coredata://') && !whole(hits[0], text)) {
        return {refusal: refuse('title_not_exact', {choices: hits.map(brief)})}
      }
      return {found: hits[0], object: at(hits[0].folder_id, hits[0].note)}
    }
    // Rewriting the body of such a note would lose what it holds besides text.
    const unsafe = object => object.passwordProtected() ? 'note_locked'
      : object.attachments.length ? 'note_has_attachments' : null
    const create = (folder, folderName, text) => {
      changing = true
      const made = N.Note({body: html(text)})
      folder.notes.push(made)
      const id = made.id()
      const object = folder.notes.byId(id) // only found if it really is in this folder
      const now = object.plaintext(), ok = plain(now) === plain(text)
      return done(Object.assign({note: id, title: object.name(), folder: folderName},
                                held(now)), ok ? 'readback' : 'not_confirmed')
    }

    const v = q.values
    if (q.operation === 'folders') {
      const list = folders(), ids = N.folders.notes.id()
      const accounts = N.accounts.name(), owned = N.accounts.folders.id()
      return done(list.map((f, k) => ({folder: f.id, name: f.name, trash: f.trash,
        account: accounts[owned.findIndex(o => o.includes(f.id))] || '',
        notes: (ids[k] || []).length}))
        .filter(f => !f.trash).map(f => ({folder: f.folder, name: f.name, account: f.account,
                                          notes: f.notes})))
    }
    if (q.operation === 'list') {
      const all = notes()
      return done({total: all.length, notes: all.slice(0, q.limit).map(brief)})
    }
    if (q.operation === 'find') {
      const all = notes()
      let hits = titled(all, v.query), where = 'title'
      if (!hits.length) { // the slower search through the texts, only when no title fits
        const ids = new Set(N.notes.whose({plaintext: {_contains: v.query}}).id())
        hits = all.filter(n => ids.has(n.note)); where = 'text'
      }
      return done({where: where, total: hits.length, notes: hits.slice(0, q.limit).map(brief)})
    }
    if (q.operation === 'create') {
      const folder = N.defaultAccount.defaultFolder
      return create(folder, folder.name(), v.text)
    }
    // The one folder an id, name or "account/name" means, or the refusal to report.
    const folderNamed = text => {
      const list = folders().filter(f => !f.trash)
      let hits = list.filter(f => f.id === text || f.name === text)
      if (!hits.length) hits = list.filter(f => fold(f.name) === fold(text))
      if (!hits.length) { // "account/folder" for names that several accounts have
        hits = list.filter(f =>
          N.folders.byId(f.id).container().name() + '/' + f.name === text)
      }
      // What a German Mac shows as "Notizen" is called "Notes" here: the default folder.
      if (!hits.length && fold(text) === 'notizen') {
        const id = N.defaultAccount.defaultFolder.id()
        hits = list.filter(f => f.id === id)
      }
      if (!hits.length) {
        return {refusal: refuse('folder_missing', {choices: list.slice(0, 20).map(f =>
          ({folder: f.id, name: f.name}))})}
      }
      if (hits.length > 1) {
        return {refusal: refuse('ambiguous_target', {choices: hits.map(f =>
          ({folder: f.id, name: N.folders.byId(f.id).container().name() + '/' + f.name}))})}
      }
      return {found: hits[0]}
    }
    if (q.operation === 'create_in') {
      const f = folderNamed(v.folder)
      if (f.refusal) return f.refusal
      return create(N.folders.byId(f.found.id), f.found.name, v.text)
    }

    const t = target(v.note, q.operation !== 'read')
    if (t.refusal) return t.refusal
    const note = t.object
    if (q.operation === 'read') {
      if (note.passwordProtected()) return refuse('note_locked')
      const text = note.plaintext()
      return done(Object.assign(brief(t.found), {text: text.slice(0, q.text_limit),
        truncated: text.length > q.text_limit, attachments: note.attachments.length}))
    }
    if (q.operation === 'append') {
      const why = unsafe(note)
      if (why) return refuse(why)
      const before = plain(note.plaintext()), body = note.body()
      changing = true
      note.body = keepSpaces(body) + html(v.text)
      const now = note.plaintext(), after = plain(now)
      const ok = after.startsWith(before) && after.endsWith(plain(v.text)) &&
        after.length >= before.length + plain(v.text).length
      return done(Object.assign(brief(t.found), {modified: note.modificationDate().toISOString()
        .slice(0, 19) + 'Z'}, held(now)), ok ? 'readback' : 'not_confirmed')
    }
    if (q.operation === 'replace') {
      const why = unsafe(note)
      if (why) return refuse(why)
      changing = true
      note.body = html(v.text)
      note.name = v.text.split('\n')[0]
      const now = note.plaintext(), ok = plain(now) === plain(v.text)
      return done(Object.assign({note: t.found.note, title: note.name(),
        previous_title: t.found.title, folder: t.found.folder}, held(now)),
        ok ? 'readback' : 'not_confirmed')
    }
    if (q.operation === 'rename') {
      const why = unsafe(note)
      if (why) return refuse(why)
      // The title is the first line: replace it and keep every other line as it was.
      const before = plain(note.plaintext()), blocks = keepSpaces(note.body()).split('\n')
      if (/^<(ul|ol|table|object)\b/i.test(blocks[0])) return refuse('first_line_not_text')
      changing = true
      note.body = [html(v.title).replace(/^<div>(.*)<\/div>$/, '<div><h1>$1</h1></div>')]
        .concat(blocks.slice(1)).join('\n')
      note.name = v.title
      const after = plain(note.plaintext()).split('\n'), old = before.split('\n')
      const ok = after[0] === plain(v.title) &&
        after.slice(1).join('\n') === old.slice(1).join('\n')
      return done({note: t.found.note, title: note.name(), previous_title: t.found.title,
        folder: t.found.folder}, ok ? 'readback' : 'not_confirmed')
    }
    if (q.operation === 'move') {
      const f = folderNamed(v.folder)
      if (f.refusal) return f.refusal
      const to = f.found
      if (to.id === t.found.folder_id) {
        return done(Object.assign(brief(t.found), {previous_folder: t.found.folder}), 'readback')
      }
      changing = true
      N.move(note, {to: N.folders.byId(to.id)})
      const ok = N.folders.byId(to.id).notes.id().includes(t.found.note) &&
        !N.folders.byId(t.found.folder_id).notes.id().includes(t.found.note)
      return done({note: t.found.note, title: t.found.title.slice(0, 200), folder: to.name,
        previous_folder: t.found.folder},
                  ok ? 'readback' : 'not_confirmed')
    }
    if (q.operation === 'delete') {
      changing = true
      N.delete(note) // Notes keeps it under "Recently Deleted"
      const gone = !N.folders.byId(t.found.folder_id).notes.id().includes(t.found.note)
      return done({deleted: brief(t.found), recoverable_in: 'Recently Deleted'},
                  gone ? 'absent' : 'not_confirmed')
    }
    return refuse('unknown_operation')
  } catch (e) {
    // -1743: the user has not allowed automation of Notes.
    if (e.errorNumber === -1743) return refuse('automation_not_allowed')
    return refuse('notes_error', {changed: changing})
  }
}
