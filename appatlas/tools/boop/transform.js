#!/usr/bin/osascript -l JavaScript
ObjC.import('JavaScriptCore')

function run(args) {
    const [mode, source] = args
    const reviewed = ["Upcase","Downcase","Trim","ReverseLines","MarkdownQuote","RemoveDuplicates","FormatJSON","MinifyJSON","URLEncode","URLDecode"]
    if (args.length !== 2 || !reviewed.includes(mode)) throw Error('Unsupported Boop operation')
    const handle = $.NSFileHandle.fileHandleForReadingAtPath(source)
    if (!handle || handle.isNil()) throw Error('Missing input')
    const data = handle.readDataOfLength(1048577)
    handle.closeFile
    const text = ObjC.unwrap($.NSString.alloc.initWithDataEncoding(data, $.NSUTF8StringEncoding))
    if (data.length > 1048576 || typeof text !== 'string' || text.includes('\0'))
        throw Error('Expected UTF-8 text up to 1 MiB')
    const path = '/Applications/Boop.app/Contents/Resources/scripts/' + mode + '.js'
    const script = $.NSString.stringWithContentsOfFileEncodingError(path, $.NSUTF8StringEncoding, null)
    const context = $.JSContext.alloc.init
    context.evaluateScript(script)
    const fn = context.evaluateScript('(function(text){const state={text:text,postInfo:function(){},postError:function(){throw Error("bad input")}};main(state);return state.text})')
    const output = fn.callWithArguments($([text]))
    if (!output.isString) throw Error('Boop could not transform the input')
    const value = ObjC.unwrap(output.toObject)
    if (typeof value !== 'string' || value.length > 4194304) throw Error('Invalid Boop output')
    $.NSFileHandle.fileHandleWithStandardOutput.writeData($(value).dataUsingEncoding($.NSUTF8StringEncoding))
}
