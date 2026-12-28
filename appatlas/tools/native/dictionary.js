#!/usr/bin/osascript -l JavaScript
// Dictionary's lookup through Dictionary Services. Usage: dictionary.js define <word>
ObjC.import('Foundation');
// The range is a struct of two longs; passed as two arguments it lands in the same registers.
ObjC.bindFunction('DCSCopyTextDefinition', ['id', ['void *', 'id', 'long', 'long']]);

function run(argv) {
  if (argv[0] !== 'define') throw new Error('unknown operation');
  const word = $(argv[1]);
  const found = ObjC.unwrap($.DCSCopyTextDefinition(null, word, 0, word.length));
  if (!found) throw new Error('no definition');
  return found;
}
