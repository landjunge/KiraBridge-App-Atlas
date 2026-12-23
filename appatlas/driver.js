// Fixed driver. The only input is one JSON argument; nothing from a card is evaluated as code.
function run(argv) {
  const q = JSON.parse(argv[0])
  const camel = s => s.split(" ").map((w, i) =>
    i ? w[0].toUpperCase() + w.slice(1) : w === w.toUpperCase() ? w.toLowerCase() : w).join("")
  const plural = s => camel(s) + "s"
  try {
    const app = Application(q.app)
    const byPath = path => {
      const parts = path.split("/").filter(x => x)
      let container = app.startupDisk
      for (const part of parts.slice(0, -1)) container = container.folders.byName(part)
      return container.items.byName(parts[parts.length - 1])
    }
    const folderAt = path => path.split("/").filter(x => x)
      .reduce((c, part) => c.folders.byName(part), app.startupDisk)
    const locate = (cls, ref) => ref.startsWith("/") ? byPath(ref) : app[plural(cls)].byId(ref)
    const plain = v => {
      if (v === null || v === undefined) return null
      if (v instanceof Date) return v.toISOString()
      if (typeof v === "function") return plain(v.id())
      return v
    }
    let value = null
    if (q.command === "exists") {
      value = locate(q.class, q.object).exists()
    } else if (q.command === "make") {
      const at = q.container.startsWith("/") ? folderAt(q.container) : locate("folder", q.container)
      const made = app.make({new: camel(q.class), at: at, withProperties: q.properties})
      value = q.container.startsWith("/") ? null : made.id()
    } else {
      const target = locate(q.class, q.object)
      if (!target.exists()) return JSON.stringify({ok: false, code: -1728, error: "no such object"})
      if (q.command === "get") value = plain(target[camel(q.property)]())
      else if (q.command === "set") target[camel(q.property)] = q.value
      else if (q.command === "delete") app.delete(target)
      else if (q.command === "duplicate") app.duplicate(target)
      else if (q.command === "move") app.move(target, {to: locate("folder", q.container)})
      else return JSON.stringify({ok: false, code: 0, error: "unsupported command"})
    }
    return JSON.stringify({ok: true, value: value})
  } catch (e) {
    return JSON.stringify({ok: false, code: e.errorNumber || 0, error: String(e.message)})
  }
}
