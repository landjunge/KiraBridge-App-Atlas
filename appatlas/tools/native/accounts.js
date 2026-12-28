#!/usr/bin/osascript -l JavaScript
// Name of the account or group with this number. An unknown number is an error, unlike with
// dscacheutil, which answers nothing and reports success. Usage: accounts.js <user|group> <id>
ObjC.import('Collaboration');

ObjC.import('stdlib');

function fail(reason) {
  $.NSFileHandle.fileHandleWithStandardError.writeData($(reason + '\n').dataUsingEncoding($.NSUTF8StringEncoding));
  $.exit(1);
}

function run(argv) {
  const authority = $.CBIdentityAuthority.defaultIdentityAuthority;
  const number = Number(argv[1]);
  if (argv.length !== 2 || !/^[0-9]{1,6}$/.test(argv[1])) fail('not a number');
  let found;
  if (argv[0] === 'user') {
    found = $.CBUserIdentity.userIdentityWithPosixUIDAuthority(number, authority);
  } else if (argv[0] === 'group') {
    found = $.CBGroupIdentity.groupIdentityWithPosixGIDAuthority(number, authority);
  } else {
    fail('unknown operation');
  }
  if (found.isNil()) fail('no such ' + argv[0]);
  return ObjC.unwrap(found.posixName);
}
