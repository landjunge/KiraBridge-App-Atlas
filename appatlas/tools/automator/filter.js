#!/usr/bin/osascript -l JavaScript
ObjC.import('Automator')

function run(args) {
    const [mode, source, term] = args
    const op = new Map([['prefix', 0], ['contains', 3], ['exclude', 4]])
    if (args.length !== 3 || !op.has(mode) || !term || term.length > 200 || /[\r\n]/.test(term))
        throw Error('Expected a filter and a single search term')
    const handle = $.NSFileHandle.fileHandleForReadingAtPath(source)
    if (!handle || handle.isNil()) throw Error('Missing input')
    const data = handle.readDataOfLength(1048577)
    handle.closeFile
    const input = ObjC.unwrap($.NSString.alloc.initWithDataEncoding(data, $.NSUTF8StringEncoding))
    if (data.length > 1048576 || typeof input !== 'string' || input.includes('\0'))
        throw Error('Expected UTF-8 text up to 1 MiB')
    const url = $.NSURL.fileURLWithPath('/System/Library/Automator/Filter Paragraphs.action')
    const action = $.AMBundleAction.alloc.initWithContentsOfURLError(url, null)
    if (ObjC.unwrap(action.bundle.bundleIdentifier) !== 'com.apple.Automator.FilterParagraphs')
        throw Error('System paragraph filter missing')
    action.parameters.setObjectForKey($(term), $('searchString'))
    action.parameters.setObjectForKey($(op.get(mode)), $('comparisonOperator'))
    const lines = input.split(/[\r\n]+/).filter(Boolean)
    const result = ObjC.deepUnwrap(action.runWithInputError($(lines), null))
    if (!Array.isArray(result)) throw Error('Filter failed')
    if (result.length) $.NSFileHandle.fileHandleWithStandardOutput.writeData(
        $(result.join('\n') + '\n').dataUsingEncoding($.NSUTF8StringEncoding))
}
