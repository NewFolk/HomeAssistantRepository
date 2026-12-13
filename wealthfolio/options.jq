def origin:
  type == "string" and
  test("\\Ahttps?://([A-Za-z0-9][A-Za-z0-9.-]*|\\[[0-9A-Fa-f:.]+\\])(:[0-9]{1,5})?\\z");

if type != "object" then error("options")
elif (.password_hash | type != "string" or
      (test("\\A\\$argon2id\\$v=19\\$m=[1-9][0-9]*,t=[1-9][0-9]*,p=[1-9][0-9]*\\$[A-Za-z0-9+/]{11,}\\$[A-Za-z0-9+/]{22,}\\z") | not))
then error("password_hash")
elif ((has("mcp_enabled") and (.mcp_enabled | type != "boolean")) or
      (has("secure_cookie") and (.secure_cookie | type != "boolean")))
then error("boolean")
elif has("allowed_origins") and (.allowed_origins | type != "array" or any(.[]; origin | not))
then error("origins")
elif has("log_level") and (.log_level != "error" and .log_level != "warn" and .log_level != "info")
then error("log_level")
else {
  password_hash,
  mcp_enabled: (.mcp_enabled // false),
  allowed_origins: ((.allowed_origins // []) | join(",")),
  secure_cookie: (if .secure_cookie then "true" else "auto" end),
  log_level: (.log_level // "info")
}
end
