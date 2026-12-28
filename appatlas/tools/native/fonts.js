#!/usr/bin/osascript -l JavaScript
// Font Book's catalogue through AppKit. Usage: fonts.js <operation> [name]
ObjC.import('AppKit');
ObjC.import('stdlib');

function fail(reason) {
  $.NSFileHandle.fileHandleWithStandardError.writeData($(reason + '\n').dataUsingEncoding($.NSUTF8StringEncoding));
  $.exit(1);
}

function font(name) {
  const found = $.NSFont.fontWithNameSize(name, 12);
  if (found.isNil() || ObjC.unwrap(found.fontName) !== name) fail('no such font');
  return found;
}

const manager = () => $.NSFontManager.sharedFontManager;

const OPERATIONS = {
  'families': () => ObjC.deepUnwrap(manager().availableFontFamilies).join('\n'),
  'faces': (family) => {
    const members = manager().availableMembersOfFontFamily(family);
    if (members.isNil() || !Number(members.count)) fail('no such family');
    return ObjC.deepUnwrap(members).map((m) => m[0]).join('\n');
  },
  'family-of': (name) => ObjC.unwrap(font(name).familyName),
  'file-of': (name) => ObjC.unwrap(
    font(name).fontDescriptor.objectForKey($('NSCTFontFileURLAttribute')).path),
};

function run(argv) {
  const operation = OPERATIONS[argv[0]];
  if (!operation) fail('unknown operation');
  if (argv[0] !== 'families' && (argv.length !== 2 || !argv[1].trim())) fail('name required');
  return operation(...argv.slice(1));
}
