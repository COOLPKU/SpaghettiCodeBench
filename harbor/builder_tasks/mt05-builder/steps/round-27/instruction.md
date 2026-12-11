# Round 27: Honor an explicit base URL

url_for accepts base_url; when present it supplies the origin instead of request_scope while preserving path/query/fragment, and malformed bases raise ValueError.
