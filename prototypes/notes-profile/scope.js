// Library only. No application lookup, launch, global search or live entry point.
// Caller must first prove isolation and supply independently bound references.
function searchA(account, folder, expected) {
    function requireMatch(ok) { if (!ok) throw Error("STOP"); }
    function checkScope() {
        requireMatch(account.id() === expected.account && folder.id() === expected.folder &&
                     folder.container().id() === expected.account && folder.shared() === false &&
                     folder.folders.length === 0 && folder.notes.length === 1);
    }
    function checkNote(note) {
        requireMatch(note.id() === expected.note && note.container().id() === expected.folder &&
                     note.shared() === false && note.passwordProtected() === false &&
                     note.modificationDate().getTime() === expected.millis);
    }
    try {
        [expected.account, expected.folder, expected.note, expected.folderB, expected.noteB].forEach(
            function(id) { requireMatch(typeof id === "string" && id.length > 0); });
        requireMatch(expected.folder !== expected.folderB && expected.note !== expected.noteB);
        checkScope();
        var note = folder.notes[0];
        checkNote(note);
        var title = note.name();
        requireMatch(title === "Nordlicht 47");
        var modified = note.modificationDate().getTime(); requireMatch(modified === expected.millis);
        var hit = note.plaintext().normalize("NFC").toLowerCase().indexOf("küstenprobe-47") >= 0;
        checkNote(note);
        checkScope();
        requireMatch(hit && note.name() === title);
        return {title: title, modified: modified};
    } catch (_) { return "STOP"; }
}
