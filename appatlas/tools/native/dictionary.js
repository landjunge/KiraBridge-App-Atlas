#!/usr/bin/osascript -l JavaScript
// Dictionary's lookup through Dictionary Services. Usage: dictionary.js define <word>
ObjC.import('Foundation');
ObjC.import('stdlib');

function fail(reason) {
  $.NSFileHandle.fileHandleWithStandardError.writeData($(reason + '\n').dataUsingEncoding($.NSUTF8StringEncoding));
  $.exit(1);
}
// The range is a struct of two longs; passed as two arguments it lands in the same registers.
ObjC.bindFunction('DCSCopyTextDefinition', ['id', ['void *', 'id', 'long', 'long']]);

function run(argv) {
  if (argv[0] !== 'define') fail('unknown operation');
  if (argv.length !== 2 || !argv[1].trim()) fail('word required');
  const word = $(argv[1].trim());
  const found = ObjC.unwrap($.DCSCopyTextDefinition(null, word, 0, word.length));
  if (!found) fail('no definition');
  return found;
}
