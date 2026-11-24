# Unicode and UTF-8

Unicode assigns every character a code point, written like U+0041 for "A" or U+0C24 for the Telugu letter "ta". A code point is an abstract number; an encoding decides how it is stored as bytes.

UTF-8 is a variable-length encoding. Code points below 128 use a single byte, identical to ASCII, which is why plain English text looks the same in both. Other characters use two, three or four bytes. Most Indian scripts, including Telugu and Devanagari, take three bytes per code point in UTF-8, and most emoji take four.

UTF-16 uses two bytes for most common characters and four bytes (a surrogate pair) for the rest. JavaScript strings and Java strings are UTF-16 internally, so `"😀".length` is 2 in JavaScript.

A frequent bug is mojibake: text encoded as UTF-8 but decoded as Latin-1 or Windows-1252, so "café" shows up as "cafÃ©". The fix is to decode with the same encoding that was used to encode, and to declare UTF-8 explicitly in HTTP headers and HTML meta tags.

What a user sees as one character can be several code points. An accented letter may be a base letter plus a combining mark, so normalising text to NFC before comparing strings avoids false mismatches.
