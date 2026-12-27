#!/usr/bin/osascript -l JavaScript
// Name of the account or group with this number. An unknown number is an error, unlike with
// dscacheutil, which answers nothing and reports success. Usage: accounts.js <user|group> <id>
ObjC.import('Collaboration');

function run(argv) {
  const authority = $.CBIdentityAuthority.defaultIdentityAuthority;
  const number = Number(argv[1]);
  if (!(Number.isInteger(number) && number >= 0)) throw new Error('not a number');
  let found;
  if (argv[0] === 'user') {
    found = $.CBUserIdentity.userIdentityWithPosixUIDAuthority(number, authority);
  } else if (argv[0] === 'group') {
    found = $.CBGroupIdentity.groupIdentityWithPosixGIDAuthority(number, authority);
  } else {
    throw new Error('unknown operation');
  }
  if (found.isNil()) throw new Error('no such ' + argv[0]);
  return ObjC.unwrap(found.posixName);
}
