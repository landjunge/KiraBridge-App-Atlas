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

const NEAR = 5 // so many notes are read one by one, more through one read of the whole list
const known = {} // note id -> folder id, a hint that is always checked by using it

// The text pieces of a body, decoded. Notes writes entities without their semicolon.
// Words that say nothing about which note is meant.
const FILLER = new Set(('notiz notizen note notes der die das den dem ein eine einen einer mein meine meinen ' +
  'meiner über von vom zu zum zur im in am an mit für und oder the my an of on about for to with and or').split(' '))

function decode(html) {
  return html.replace(/&(amp|lt|gt|quot|nbsp|#\d+);?/g, (all, name) =>
    ({amp: '&', lt: '<', gt: '>', quot: '"', nbsp: ' '})[name] ||
    String.fromCodePoint(Number(name.slice(1))))
}

// The body with one passage replaced and every other character and style kept, or null when
// the passage is not inside one piece of equally styled text.
function edited(body, old, fresh) {
  const parts = body.split(/(<[^>]*>)/)
  const spaces = t => t.replace(/\u00a0/g, ' ')
  const hits = parts.map((part, i) => i % 2 ? -1 : spaces(decode(part)).indexOf(old))
  const at = hits.findIndex(h => h >= 0)
  if (at < 0) return null
  const text = spaces(decode(parts[at]))
  const safe = t => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/\n/g, '<br>')
  parts[at] = safe(text.slice(0, hits[at]) + fresh + text.slice(hits[at] + old.length))
  return keepSpaces(parts.join(''))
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
    const stamp = date => date.toISOString().slice(0, 19) + 'Z'
    const held = text => ({text: text.slice(0, 2000), truncated: text.length > 2000})
    // Addressed through its folder, a note answers several times faster than through the app.
    const at = (folder, id) => N.folders.byId(folder).notes.byId(id)
    let list = null
    const folders = () => {
      if (list) return list
      const ids = N.folders.id(), names = N.folders.name()
      if (ids.length !== names.length) throw new Error('the folders changed while read')
      list = ids.map((id, i) => ({id: id, name: names[i], trash: TRASH.includes(names[i])}))
      return list
    }
    // One request returns everything about a note.
    const whole = (folder, object) => {
      const p = object.properties()
      known[p.id] = folder.id
      return {note: p.id, title: p.name, folder: folder.name, folder_id: folder.id,
              modified: p.modificationDate, locked: p.passwordProtected,
              text: p.passwordProtected ? '' : p.plaintext || '', body: p.body || ''}
    }
    const brief = n => Object.assign({note: n.note, title: n.title.slice(0, 200),
      folder: n.folder, modified: stamp(n.modified)},
      n.text ? {preview: n.text.split('\n').slice(1).join(' ').trim().slice(0, 100)} : {})
    const newest = all => all.sort((a, b) => b.modified - a.modified)
    // Every title outside the trash, from one request: {title, k: folder, i: place in it}.
    let sizes = []
    const titles = () => {
      const found = []
      folders()
      N.folders.notes.name().forEach((names, k) => {
        sizes[k] = (names || []).length
        if (!list[k].trash) (names || []).forEach((t, i) => found.push({title: t, k: k, i: i}))
      })
      return found
    }
    // The notes behind these titles: a few one by one, many through the whole list.
    const notes = (rows, limit) => {
      if (rows.length <= NEAR) {
        return newest(rows.map(r => {
          const n = whole(list[r.k], N.folders.byId(list[r.k].id).notes[r.i])
          if (n.title !== r.title) throw new Error('the list of notes changed while read')
          return n
        }))
      }
      const ids = N.folders.notes.id(), dates = N.folders.notes.modificationDate()
      return newest(rows.map(r => {
        if (ids[r.k].length !== sizes[r.k] || dates[r.k].length !== sizes[r.k]) {
          throw new Error('the list of notes changed while read')
        }
        known[ids[r.k][r.i]] = list[r.k].id
        return {note: ids[r.k][r.i], title: r.title, folder: list[r.k].name,
                folder_id: list[r.k].id, modified: dates[r.k][r.i]}
      })).slice(0, limit)
    }
    // Notes whose text holds every one of these passages, as rows of titles().
    const holding = (all, passages) => {
      const each = passages.map(p => ({plaintext: {_contains: p}}))
      const ids = new Set(N.notes.whose(each.length > 1 ? {_and: each} : each[0]).id())
      if (!ids.size) return []
      const lists = N.folders.notes.id()
      return all.filter(r => ids.has(lists[r.k][r.i]))
    }
    // Without accents, so that "zurich" finds "Zürich".
    const bare = text => fold(text).normalize('NFD').replace(/\p{M}/gu, '')
    const words = text => {
      const all = fold(text).split(/[^\p{L}\p{N}]+/u).filter(w => w.length > 1)
      const telling = all.filter(w => !FILLER.has(w))
      return telling.length ? telling : all
    }
    // Does the title hold the word, one that begins alike (Woche, Wochen) or a long part of
    // it (Zahnarzt for Zahnarzttermin)?
    const alike = (title, word) => {
      const stem = bare(word), low = bare(title)
      return low.includes(stem.length > 5 ? stem.slice(0, -2) : stem) ||
        (stem.length > 8 && low.split(/[^\p{L}\p{N}]+/u).some(t => t.length > 4 && stem.includes(t)))
    }
    // Rows whose title is the text, and else rows whose title holds it.
    const titled = (all, text) => {
      const low = fold(text)
      const same = all.filter(r => r.title === text)
      const exact = same.length ? same : all.filter(r => fold(r.title) === low)
      if (exact.length) return {exact: true, rows: exact}
      const part = all.filter(r => fold(r.title).includes(low))
      if (part.length) return {exact: false, rows: part}
      // Notes cuts long titles short with an ellipsis: compare with the whole first line.
      if (all.some(r => r.title.endsWith('…'))) {
        const cut = holding(all.filter(r => r.title.endsWith('…')), [text.trim().normalize('NFC')])
        const lines = cut.slice(0, 20).map(r => [r, fold(whole(list[r.k],
          N.folders.byId(list[r.k].id).notes[r.i]).text.split('\n')[0])])
        const full = lines.filter(([, line]) => line === low)
        if (full.length) return {exact: true, rows: full.map(l => l[0])}
        return {exact: false, rows: lines.filter(([, line]) => line.includes(low)).map(l => l[0])}
      }
      return {exact: false, rows: []}
    }
    // Titles that share words with a text no title holds.
    const similar = (all, text) => {
      const wanted = words(text)
      return all.map(r => [r, wanted.filter(w => alike(r.title, w)).length])
        .filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]).slice(0, NEAR).map(([r]) => r)
    }
    // The note an id or (part of a) title names, or the refusal to report. A change
    // needs the id or the whole title: part of one may name another note.
    const target = (text, change) => {
      text = text.trim()
      if (text.startsWith('x-coredata://')) {
        let n = null
        const hint = known[text] && folders().find(f => f.id === known[text] && !f.trash)
        if (hint) try { n = whole(hint, at(hint.id, text)) } catch (e) { n = null }
        if (!n) { // ids alone say which folder holds it
          const lists = (folders(), N.folders.notes.id())
          const k = lists.findIndex((ids, i) => !list[i].trash && (ids || []).includes(text))
          if (k < 0) return {refusal: refuse('target_missing')}
          n = whole(list[k], at(list[k].id, text))
        }
        return {found: n, object: at(n.folder_id, n.note)}
      }
      const all = titles(), hits = titled(all, text)
      if (!hits.rows.length) {
        const near = notes(similar(all, text), NEAR)
        return {refusal: refuse('target_missing', near.length ? {choices: near.map(brief)} : {})}
      }
      if (hits.rows.length > 1) {
        return {refusal: refuse('ambiguous_target', {choices: notes(hits.rows, 20).map(brief)})}
      }
      const n = notes(hits.rows, 1)[0]
      if (change && !hits.exact) {
        return {refusal: refuse('title_not_exact', {choices: [brief(n)]})}
      }
      return {found: n, object: at(n.folder_id, n.note)}
    }
    // Why the body of a note must not be written back. The body Notes hands out has no link
    // addresses, no numbering and no ticks: writing it back would drop them silently.
    const unsafe = (n, object, formatting) => n.locked ? 'note_locked'
      : object.attachments.length ? 'note_has_attachments'
        : formatting !== 'may_change' && /<(ul|ol|u|a)\b/i.test(n.body) ? 'formatting_at_risk'
          : null
    // The one folder an id, name or "account/name" means, or the refusal to report.
    const folderNamed = text => {
      text = text.trim()
      const live = folders().filter(f => !f.trash)
      const path = f => N.folders.byId(f.id).container().name() + '/' + f.name
      let hits = live.filter(f => f.id === text || f.name === text)
      if (!hits.length) hits = live.filter(f => fold(f.name) === fold(text))
      if (!hits.length && text.includes('/')) {
        hits = live.filter(f => fold(text).endsWith('/' + fold(f.name)) &&
                                fold(path(f)) === fold(text))
      }
      // Several accounts have a folder "Notes" (shown as "Notizen" on a German Mac): the
      // default one is meant unless the account is named.
      if (hits.length > 1 || (!hits.length && fold(text) === 'notizen')) {
        const id = N.defaultAccount.defaultFolder.id()
        const standard = (hits.length ? hits : live).filter(f => f.id === id)
        if (standard.length) return {found: {id: id, name: path(standard[0])}}
      }
      if (!hits.length) {
        return {refusal: refuse('folder_missing', {choices: live.slice(0, 20).map(f =>
          ({folder: f.id, name: f.name}))})}
      }
      if (hits.length > 1) {
        return {refusal: refuse('ambiguous_target', {choices: hits.map(f =>
          ({folder: f.id, name: path(f)}))})}
      }
      return {found: hits[0]}
    }
    const gone = (folder, id) => {
      try { at(folder, id).name(); return false } catch (e) {
        if (e.errorNumber === -1728) return true
        throw e
      }
    }
    const create = (folder, text) => {
      changing = true
      const place = N.folders.byId(folder.id), made = N.Note({body: html(text)})
      place.notes.push(made)
      const now = whole(folder, place.notes.byId(made.id())) // only found if it is in this folder
      return done(Object.assign({note: now.note, title: now.title, folder: folder.name},
        held(now.text)), plain(now.text) === plain(text) ? 'readback' : 'not_confirmed')
    }

    const v = q.values
    if (q.operation === 'folders') {
      const ids = N.folders.notes.id(), accounts = N.accounts.name()
      const owned = N.accounts.folders.id()
      return done(folders().map((f, k) => ({folder: f.id, name: f.name, trash: f.trash,
        account: accounts[owned.findIndex(o => o.includes(f.id))] || '',
        notes: (ids[k] || []).length}))
        .filter(f => !f.trash).map(f => ({folder: f.folder, name: f.name, account: f.account,
                                          notes: f.notes})))
    }
    if (q.operation === 'list') {
      const all = titles()
      return done({total: all.length, notes: notes(all, q.limit).slice(0, q.limit).map(brief)})
    }
    if (q.operation === 'find') {
      const all = titles(), text = v.query.trim().normalize('NFC'), many = words(text)
      let where = 'title', rows = titled(all, text)
      // Every title that holds the text, not only the one that is it.
      rows = rows.exact ? all.filter(r => fold(r.title).includes(fold(text)) ||
                                          rows.rows.includes(r)) : rows.rows
      if (!rows.length) {
        rows = all.filter(r => many.every(w => bare(r.title).includes(bare(w))))
      }
      if (!rows.length) { // the slower search through the texts, only when no title fits
        where = 'text'
        rows = holding(all, [text])
        if (!rows.length && many.length > 1) {
          rows = all.filter(r => many.every(w => alike(r.title, w)))
          if (rows.length) where = 'title'
        }
        if (!rows.length && (many.length > 1 || many[0] !== fold(text))) rows = holding(all, many)
      }
      if (!rows.length) { // nothing holds all of it: say so, and show what comes closest
        let near = similar(all, text)
        if (!near.length) {
          const long = many.filter(w => w.length > 3).sort((a, b) => b.length - a.length)
          for (const w of long.slice(0, 3)) {
            near = holding(all, [w]).slice(0, NEAR)
            if (near.length) break
          }
        }
        return done({where: 'nowhere', total: 0, notes: [],
                     similar: notes(near, NEAR).map(brief)})
      }
      const shown = notes(rows, q.limit).slice(0, q.limit).map(brief)
      return done({where: where, total: rows.length, notes: shown})
    }
    if (q.operation === 'create') {
      const folder = N.defaultAccount.defaultFolder
      return create({id: folder.id(), name: folder.name()}, v.text)
    }
    if (q.operation === 'create_in') {
      const f = folderNamed(v.folder)
      return f.refusal || create(f.found, v.text)
    }

    const t = target(v.note, q.operation !== 'read')
    if (t.refusal) return t.refusal
    const note = t.object, was = t.found
    const now = () => whole({id: was.folder_id, name: was.folder}, note)
    const same = n => ({note: n.note, title: n.title, folder: n.folder, modified: stamp(n.modified)})
    if (q.operation === 'read') {
      if (was.locked) return refuse('note_locked')
      return done(Object.assign(same(was), {text: was.text.slice(0, q.text_limit),
        truncated: was.text.length > q.text_limit, attachments: note.attachments.length}))
    }
    if (q.operation === 'move') {
      const f = folderNamed(v.folder)
      if (f.refusal) return f.refusal
      const to = f.found, moved = to.id !== was.folder_id
      if (moved) {
        changing = true
        N.move(note, {to: N.folders.byId(to.id)})
      }
      const there = !gone(to.id, was.note) && (!moved || gone(was.folder_id, was.note))
      known[was.note] = to.id
      return done({note: was.note, title: was.title, folder: to.name,
        previous_folder: was.folder}, there ? 'readback' : 'not_confirmed')
    }
    if (q.operation === 'delete') {
      changing = true
      N.delete(note) // Notes keeps it under "Recently Deleted"
      return done({deleted: brief(was), recoverable_in: 'Recently Deleted'},
                  gone(was.folder_id, was.note) ? 'absent' : 'not_confirmed')
    }

    // The remaining operations write the body.
    const why = unsafe(was, note, q.operation === 'replace' ? 'may_change' : v.formatting)
    if (why) return refuse(why)
    const before = plain(was.text)
    if (q.operation === 'append') {
      changing = true
      note.body = keepSpaces(was.body) + html(v.text)
      const n = now(), after = plain(n.text)
      const ok = after.startsWith(before) && after.endsWith(plain(v.text)) &&
        after.length >= before.length + plain(v.text).length
      return done(Object.assign(same(n), held(n.text)), ok ? 'readback' : 'not_confirmed')
    }
    if (q.operation === 'edit') {
      const old = plain(v.old), count = before.split(old).length - 1
      if (!old || !count) return refuse('passage_missing', {text: before.slice(0, 2000)})
      if (count > 1) return refuse('passage_ambiguous', {count: count})
      const body = old.includes('\n') ? null : edited(was.body, old, v.new)
      if (body === null) return refuse('passage_not_in_one_piece')
      changing = true
      note.body = body
      const first = before.indexOf(old) + old.length <= before.split('\n')[0].length
      if (first) note.name = before.replace(old, () => v.new).split('\n')[0]
      const n = now()
      return done(Object.assign(same(n), {replaced: old, by: v.new}, held(n.text)),
        plain(n.text) === plain(before.replace(old, () => v.new)) ? 'readback' : 'not_confirmed')
    }
    if (q.operation === 'replace') {
      changing = true
      note.body = html(v.text)
      note.name = v.text.split('\n')[0]
      const n = now()
      return done(Object.assign(same(n), {previous_title: was.title}, held(n.text)),
        plain(n.text) === plain(v.text) ? 'readback' : 'not_confirmed')
    }
    if (q.operation === 'rename') {
      // The title is the first line: replace it and keep every other line as it was.
      const blocks = keepSpaces(was.body).split('\n')
      if (/^<(ul|ol|table|object)\b/i.test(blocks[0])) return refuse('first_line_not_text')
      changing = true
      note.body = [html(v.title).replace(/^<div>(.*)<\/div>$/, '<div><h1>$1</h1></div>')]
        .concat(blocks.slice(1)).join('\n')
      note.name = v.title
      const n = now(), after = plain(n.text).split('\n')
      const ok = after[0] === plain(v.title) &&
        after.slice(1).join('\n') === before.split('\n').slice(1).join('\n')
      return done(Object.assign(same(n), {previous_title: was.title}),
        ok ? 'readback' : 'not_confirmed')
    }
    return refuse('unknown_operation')
  } catch (e) {
    // -1743: the user has not allowed automation of Notes.
    if (e.errorNumber === -1743) return refuse('automation_not_allowed')
    return refuse(changing ? 'notes_error' : 'notes_busy', {changed: changing})
  }
}
