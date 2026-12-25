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
    const brief = n => ({note: n.note, title: n.title.slice(0, 200), folder: n.folder,
                         modified: n.modified.toISOString().slice(0, 19) + 'Z'})
    const titled = (all, text) => {
      const low = text.toLowerCase()
      const exact = all.filter(n => n.title === text)
      const hits = exact.length ? exact : all.filter(n => n.title.toLowerCase().includes(low))
      if (hits.length) return hits
      // Notes cuts long titles short: compare with the whole first line of the text.
      const matching = N.notes.whose({plaintext: {_contains: text}})
      if (!matching.id().length) return []
      const ids = matching.id(), texts = matching.plaintext()
      const first = new Set(ids.filter((id, i) =>
        texts[i].split('\n')[0].toLowerCase().includes(low)))
      return all.filter(n => first.has(n.note))
    }
    // Addressed through its folder, a note answers several times faster than through the app.
    const at = (folder, id) => N.folders.byId(folder).notes.byId(id)
    // The note an id or (part of a) title names, or the refusal to report.
    const target = text => {
      let hits
      if (text.startsWith('x-coredata://')) { // ids alone say which folder holds it
        const list = folders(), ids = N.folders.notes.id()
        const k = ids.findIndex((in_folder, i) => !list[i].trash && in_folder.includes(text))
        if (k < 0) return {refusal: refuse('target_missing')}
        const object = at(list[k].id, text)
        hits = [{note: text, title: object.name(), folder: list[k].name, folder_id: list[k].id,
                 modified: object.modificationDate()}]
      } else {
        hits = titled(notes(), text)
      }
      if (!hits.length) return {refusal: refuse('target_missing')}
      if (hits.length > 1) {
        return {refusal: refuse('ambiguous_target', {choices: hits.slice(0, 20).map(brief)})}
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
      const ok = plain(object.plaintext()) === plain(text)
      return done({note: id, title: object.name(), folder: folderName},
                  ok ? 'readback' : 'not_confirmed')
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
    if (q.operation === 'create_in') {
      const list = folders().filter(f => !f.trash)
      let hits = list.filter(f => f.id === v.folder || f.name === v.folder)
      if (!hits.length) { // "account/folder" for names that several accounts have
        hits = list.filter(f =>
          N.folders.byId(f.id).container().name() + '/' + f.name === v.folder)
      }
      if (!hits.length) return refuse('folder_missing')
      if (hits.length > 1) {
        return refuse('ambiguous_target', {choices: hits.map(f =>
          ({folder: f.id, name: N.folders.byId(f.id).container().name() + '/' + f.name}))})
      }
      return create(N.folders.byId(hits[0].id), hits[0].name, v.text)
    }

    const t = target(v.note)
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
      const after = plain(note.plaintext())
      const ok = after.startsWith(before) && after.endsWith(plain(v.text)) &&
        after.length >= before.length + plain(v.text).length
      return done(brief(t.found), ok ? 'readback' : 'not_confirmed')
    }
    if (q.operation === 'delete') {
      changing = true
      N.delete(note) // Notes keeps it under "Recently Deleted"
      const gone = !N.folders.byId(t.found.folder_id).notes.id().includes(t.found.note)
      return done({deleted: brief(t.found)}, gone ? 'absent' : 'not_confirmed')
    }
    return refuse('unknown_operation')
  } catch (e) {
    // -1743: the user has not allowed automation of Notes.
    if (e.errorNumber === -1743) return refuse('automation_not_allowed')
    return refuse('notes_error', {changed: changing})
  }
}
