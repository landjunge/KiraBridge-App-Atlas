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
  'meiner über von vom zu zum zur im in am an mit für und oder the my an of on about for to with and or ' +
  'wann wo was wer wie welche welcher welches ist sind war hat habe hab ich wir es kommt steht ' +
  'gibt what when where who which how is are did do does have has it ' +
  'aus nach bei kostet heißt läuft').split(' '))

// Letters to add, drop, change or swap to get from one word to the other, up to a limit.
function distance(a, b, limit) {
  if (Math.abs(a.length - b.length) > limit) return limit + 1
  let before = [], last = Array.from({length: b.length + 1}, (_, j) => j)
  for (let i = 1; i <= a.length; i++) {
    const row = [i]
    for (let j = 1; j <= b.length; j++) {
      row[j] = Math.min(last[j] + 1, row[j - 1] + 1, last[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1))
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
        row[j] = Math.min(row[j], before[j - 2] + 1)
      }
    }
    if (Math.min(...row) > limit) return limit + 1
    before = last; last = row
  }
  return last[b.length]
}

// A slip or another form of the word: one letter in short words, two in long ones. Short
// words must begin alike, or "Haus" would find "Maus".
function slip(word, other) {
  // The same long beginning: Steuerberater, Steuerberatung.
  let same = 0
  while (same < word.length && word[same] === other[same]) same++
  if (same > 5 && same * 4 >= Math.max(word.length, other.length) * 3) return true
  // Four letters are too few for a slip; only the ending may differ (Idea, Idee).
  if (word.length === 4) return other.length === 4 && same === 3
  const limit = word.length < 5 ? 0 : word.length < 8 ? 1 : 2
  if (!limit || other.length < 3 || (word.length < 6 && word[0] !== other[0])) return false
  return distance(word, other, limit) <= limit
}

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
    // A validated object path for subsequent reads on the general Apple Events card.
    // The folder must be re-discovered after a move.
    const ref = (folder, note) => 'kbref:' + JSON.stringify([
      {class: 'folder', id: folder}, {class: 'note', id: note}])
    const brief = n => Object.assign({note: n.note, title: n.title.slice(0, 200),
      folder: n.folder, ref: ref(n.folder_id, n.note), modified: stamp(n.modified)},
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
    // The text of every note, from one request, as texts()[folder][place].
    let read = null
    const texts = () => {
      if (read) return read
      read = N.folders.notes.plaintext()
      if (read.some((t, k) => (t || []).length !== sizes[k])) {
        throw new Error('the list of notes changed while read')
      }
      return read
    }
    const textOf = r => texts()[r.k][r.i] || ''
    // Without accents, so that "zurich" finds "Zürich".
    const bare = text => fold(text).normalize('NFD').replace(/\p{M}/gu, '')
      .replace(/ß/g, 'ss')
    // Best match first, unlike notes(), which puts the newest first.
    const inOrder = rows => rows.slice(0, NEAR).map(r => notes([r], 1)[0])
    const words = text => {
      const all = fold(text).split(/[^\p{L}\p{N}]+/u).filter(w => w.length > 1)
      const telling = all.filter(w => !FILLER.has(w))
      return telling.length ? telling : all
    }
    const parts = low => new Set(low.split(/[^\p{L}\p{N}]+/u).filter(Boolean))
    // Title and text of a note without accents and case, and their words, worked out once.
    const lowered = r => {
      if (!r.low) {
        const text = textOf(r)
        const title = bare(r.title.endsWith('…') ? text.split('\n')[0] : r.title)
        r.low = {title: title, text: bare(text), inTitle: parts(title)}
        r.low.inText = parts(r.low.text)
      }
      return r.low
    }
    // slip() for the same two words is asked for in many notes: answer it once.
    const slips = {}
    const slipped = (word, t) => {
      const seen = slips[word] || (slips[word] = new Map())
      if (!seen.has(t)) seen.set(t, slip(word, t))
      return seen.get(t)
    }
    // How well a text holds a word: 2 as written, 1 in another form (Woche, Wochen), with a slip
    // of the pen or, in a title, as its larger part (Zahnarzt for Zahnarzttermin), 0 not at all.
    const holds = (low, tokens, word, compound) => {
      if (low.includes(word)) return 2
      if (word.length > 5 && low.includes(word.slice(0, -2))) return 1
      for (const t of tokens) {
        if ((compound && t.length > 5 && t.length * 2 >= word.length && word.includes(t)) ||
            slipped(word, t)) return 1
      }
      return 0
    }
    // Rows by how much of what was asked they hold, best first. A word counts by how few notes
    // hold it ("Dachrinne" says more than "alles"), and in a title more than in a text.
    const ranked = (all, wanted) => {
      const table = all.map(r => {
        const {title, text, inTitle, inText} = lowered(r)
        return wanted.map(w => {
          const a = holds(title, inTitle, w, true)
          return Math.max(a * 2, a === 2 ? 0 : holds(text, inText, w, false) * 1.5)
        })
      })
      const weight = wanted.map((_, k) =>
        Math.log(1 + all.length / Math.max(1, table.filter(line => line[k]).length)) ** 2)
      const whole = weight.reduce((a, b) => a + b, 0)
      return table.map((line, i) => ({
        row: all[i], found: line.filter(Boolean).length,
        share: line.reduce((sum, v, k) => sum + (v ? weight[k] : 0), 0) / whole,
        score: line.reduce((sum, v, k) => sum + v * weight[k], 0)}))
        .filter(x => x.found).sort((a, b) => b.score - a.score)
    }
    // Half of what counts, or one word that says nearly all of it.
    const meant = x => x.share >= (x.found > 1 ? 0.5 : 0.65)
    // The notes a text means: as written, then by its words, then allowing slips.
    // Is the word written there? As a word, the beginning of one (Auto, Autohaus) or, when long
    // enough to mean something, inside one (Kellerregal). "Mai" is not written in "E-Mail".
    const written = (low, tokens, word) => tokens.has(word) ||
      (word.length > 4 && low.includes(word)) ||
      (word.length === 4 && [...tokens].some(t => t.startsWith(word)))
    // Every note a text means, as {where, rows, near}: all that hold it in the title or in the
    // text, titles first. What only resembles it is near; it counts when nothing holds the text.
    const search = (all, text) => {
      const low = bare(text), many = words(text).map(bare)
      const phrase = /[^\p{L}\p{N}]/u.test(low) // more than one plain word
      const inTitle = [], inText = [], inside = []
      const hold = (body, tokens) => {
        if (phrase && body.includes(low)) return true
        return many.length > 0 && many.every(w => body.includes(w)) && many.every(w => written(body, tokens, w))
      }
      for (const r of all) {
        const {title: title, text: body} = lowered(r) // the text begins with the title
        if (hold(title, r.low.inTitle)) inTitle.push(r)
        else if (hold(body, r.low.inText)) inText.push(r)
        else if (many.length ? many.every(w => body.includes(w)) : body.includes(low)) {
          inside.push(r)
        }
      }
      const rows = inTitle.concat(inText)
      const like = many.some(w => w.length > 3) ? ranked(all, many) : []
      const full = like.filter(x => x.found === many.length)
      if (rows.length) {
        const have = new Set(rows.concat(inside))
        return {where: !inText.length ? 'title' : inTitle.length ? 'title and text' : 'text',
                titles: inTitle.length, rows: rows,
                near: inside.concat(full.map(x => x.row).filter(r => !have.has(r)))}
      }
      if (inside.length) return {where: 'similar', titles: 0, rows: inside, near: []}
      if (full.length) {
        // Of notes that hold every word somehow, those clearly behind the best are chance.
        // One that lacks a word but fits better still counts: long texts hold much by chance.
        const best = full[0].score
        const good = like.filter(x => x.found === many.length ? x.score >= best * 0.75
          : meant(x) && x.score >= best)
        return {where: 'similar', titles: 0, rows: good.map(x => x.row),
                near: like.filter(x => !good.includes(x)).slice(0, 3).map(x => x.row)}
      }
      // Most of what counts, and clearly ahead of every other note: that one is meant.
      if (like.length && meant(like[0]) &&
          (like.length === 1 || like[0].score >= like[1].score * 1.25)) {
        return {where: 'similar', titles: 0, rows: [like[0].row],
                near: like.slice(1, 4).map(x => x.row)}
      }
      return {where: 'nowhere', titles: 0, rows: [], near: like.slice(0, NEAR).map(x => x.row)}
    }
    // The place in the text that was found, so that the hit explains itself.
    const passage = (r, text) => {
      const flat = textOf(r).replace(/\s+/g, ' ').trim(), low = bare(flat)
      const at = [bare(text), ...words(text).map(bare).sort((a, b) => b.length - a.length)]
        .map(w => low.indexOf(w)).find(k => k >= 0)
      if (at === undefined) return {}
      const from = Math.max(0, at - 40)
      return {passage: (from ? '…' : '') + flat.slice(from, at + 80) +
                       (at + 80 < flat.length ? '…' : '')}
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
      const cut = all.filter(r => r.title.endsWith('…'))
        .map(r => [r, fold(textOf(r).split('\n')[0])])
      const full = cut.filter(([, line]) => line === low)
      if (full.length) return {exact: true, rows: full.map(l => l[0])}
      const some = cut.filter(([, line]) => line.includes(low))
      if (some.length) return {exact: false, rows: some.map(l => l[0])}
      return {exact: false, rows: []}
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
        const found = search(all, text), rows = found.rows.length ? found.rows : found.near
        if (change || found.titles !== 1) {
          return {refusal: refuse('target_missing', rows.length
            ? {choices: inOrder(rows.slice(0, NEAR)).map(brief)} : {})}
        }
        hits.rows = rows.slice(0, 1) // reading the one note that is meant changes nothing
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
      return done(Object.assign({note: now.note, title: now.title, folder: folder.name, ref: ref(folder.id, now.note)},
        held(now.text)), plain(now.text) === plain(text) ? 'readback' : 'not_confirmed')
    }

    const v = q.values
    if (q.operation === 'accounts') {
      const current = N.defaultAccount.id()
      return done(N.accounts.id().map(id => {
        const a = N.accounts.byId(id)
        return {account: id, name: a.name(), is_default: id === current,
          default_folder: a.defaultFolder.id()}
      }))
    }
    if (q.operation === 'list_folder') {
      const f = folderNamed(v.folder)
      if (f.refusal) return f.refusal
      const place = N.folders.byId(f.found.id)
      const ids = place.notes.id()
      const rows = ids.slice(0, q.limit).map(id =>
        ({note: id, ref: ref(f.found.id, id), title: place.notes.byId(id).name().slice(0, 200)}))
      return done({folder: f.found.id, name: place.name(), total: ids.length,
        notes: rows, truncated: rows.length < ids.length})
    }
    if (['create_folder', 'rename_folder', 'delete_empty_folder'].includes(q.operation)) {
      const name = v.name.trim()
      if (name !== v.name || name.length > 200 || name.includes('/') ||
          TRASH.some(s => fold(s) === fold(name))) return refuse('invalid_folder_name')
      const account = N.defaultAccount
      const collision = () => folders().some(f => fold(f.name) === fold(name))
      if (q.operation === 'create_folder') {
        if (collision()) return refuse('folder_exists')
        const made = N.Folder({name: name})
        changing = true
        account.folders.push(made)
        const id = made.id()
        const actual = account.folders.byId(id).name()
        return done({folder: id, name: actual}, actual === name ? 'readback' : 'not_confirmed')
      }
      const match = folders().find(f => !f.trash && f.id === v.folder)
      if (!match) return refuse('folder_id_required')
      const id = match.id, obj = N.folders.byId(id)
      if (!account.folders.id().includes(id) || id === account.defaultFolder.id() ||
          obj.shared() || obj.container().id() !== account.id()) return refuse('protected_folder')
      if (q.operation === 'rename_folder') {
        if (collision()) return refuse('folder_exists')
        changing = true
        obj.name = name
        const actual = N.folders.byId(id).name()
        return done({folder: id, name: actual, previous_name: match.name},
                    actual === name ? 'readback' : 'not_confirmed')
      }
      if (obj.name() !== name) return refuse('folder_name_mismatch')
      if (obj.folders.length || obj.notes.length) return refuse('folder_not_empty')
      changing = true
      N.delete(obj)
      return done({folder: id, name: name}, N.folders.id().includes(id) ? 'not_confirmed' : 'absent')
    }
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
      const found = search(titles(), v.query), ids = N.folders.notes.id()
      if (found.where === 'nowhere') { // say so, and show what comes closest
        return done({where: 'nowhere', total: 0, notes: [], similar: inOrder(found.near).map(brief)})
      }
      const dates = N.folders.notes.modificationDate()
      const line = (r, where) => {
        if (ids[r.k].length !== sizes[r.k] || dates[r.k].length !== sizes[r.k]) {
          throw new Error('the list of notes changed while read')
        }
        const id = ids[r.k][r.i]
        known[id] = list[r.k].id
        return Object.assign({note: id, title: r.title.slice(0, 200), folder: list[r.k].name,
          modified: dates[r.k][r.i], ref: ref(list[r.k].id, id), row: r}, where ? {where: where} : {})
      }
      const told = n => {
        const place = passage(n.row, v.query)
        delete n.row
        return Object.assign(n, {modified: stamp(n.modified)}, place)
      }
      const of = (rows, where) => newest(rows.map(r => line(r, where)))
      const hits = found.where === 'similar' ? found.rows.map(r => line(r, 'similar'))
        : of(found.rows.slice(0, found.titles), 'title').concat(
          of(found.rows.slice(found.titles), 'text'))
      const result = {where: found.where, total: hits.length, notes: hits.slice(0, q.limit).map(told)}
      if (hits.length > q.limit) { // the rest, short, so that none is left out unseen
        result.more = hits.slice(q.limit, q.limit + 100).map(n => ({note: n.note, title: n.title.slice(0, 80)}))
      }
      if (found.near.length) {
        result.similar_total = found.near.length
        result.similar = found.near.slice(0, NEAR).map(r => told(line(r)))
      }
      return done(result)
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
    const same = n => ({note: n.note, title: n.title, folder: n.folder, ref: ref(n.folder_id, n.note), modified: stamp(n.modified)})
    if (q.operation === 'attachments') {
      if (was.locked) return refuse('note_locked')
      // Notes may return the same attachment ID twice, even for one file.
      const ids = Array.from(new Set(note.attachments.id()))
      return done({note: was.note, total: ids.length, truncated: ids.length > q.limit,
        attachments: ids.slice(0, q.limit).map(id =>
          ({attachment: id, name: note.attachments.byId(id).name()}))})
    }
    if (q.operation === 'read') {
      if (was.locked) return refuse('note_locked')
      return done(Object.assign(same(was), {text: was.text.slice(0, q.text_limit),
        truncated: was.text.length > q.text_limit, attachments: new Set(note.attachments.id()).size}))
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
        previous_folder: was.folder, ref: ref(to.id, was.note)}, there ? 'readback' : 'not_confirmed')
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
