#!/usr/bin/osascript -l JavaScript
// Font Book's catalogue through AppKit. Usage: fonts.js <operation> [name]
ObjC.import('AppKit');

function font(name) {
  const found = $.NSFont.fontWithNameSize(name, 12);
  if (found.isNil() || ObjC.unwrap(found.fontName) !== name) throw new Error('no such font');
  return found;
}

const manager = () => $.NSFontManager.sharedFontManager;

const OPERATIONS = {
  'families': () => ObjC.deepUnwrap(manager().availableFontFamilies).join('\n'),
  'faces': (family) => {
    const members = manager().availableMembersOfFontFamily(family);
    if (members.isNil() || !Number(members.count)) throw new Error('no such family');
    return ObjC.deepUnwrap(members).map((m) => m[0]).join('\n');
  },
  'family-of': (name) => ObjC.unwrap(font(name).familyName),
  'file-of': (name) => ObjC.unwrap(
    font(name).fontDescriptor.objectForKey($('NSCTFontFileURLAttribute')).path),
};

function run(argv) {
  const operation = OPERATIONS[argv[0]];
  if (!operation) throw new Error('unknown operation');
  return operation(...argv.slice(1));
}
