# Round 19: Escape generated path segments

URL generation must percent-encode path parameter values as one segment, preserving slash boundaries; generated '/files/{name}' with 'a/b' must not create two segments.
