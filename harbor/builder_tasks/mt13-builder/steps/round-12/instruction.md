# Round 12: Query percent and plus decoding

Decode query keys and values: "+" becomes a space, %XX sequences decode as UTF-8, invalid escapes such as %ZZ stay literal, and a decoded "=" inside a value is preserved because splitting happens first.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "q=%C3%A9+ok" yields "\u00e9 ok"
- "bad=%ZZ" stays "%ZZ"

Errors and side effects:
Decoding uses replacement for undecodable bytes and never raises for malformed escapes.
