Research material developments in {{TOPIC}} from {{WINDOW_START}} through
{{WINDOW_END}}, inclusive, using live web search.

Return at most {{MAX_EVENTS}} events. Five or six strong events are enough.

- Focus on capacity, power and grid constraints, cooling and water, financing,
  and policy.
- Consolidate multiple reports about the same development into one event.
- Use the date on which the development happened or was announced, and label
  `date_basis` as `occurrence` or `announcement`. Use `publication` only when no
  clearer event date is available.
- Prefer primary sources and add a reputable corroborating source when useful.
- For each source, retain its publisher, page title, publication date, and direct
  URL. Skip claims that you cannot support.
- List the main organizations and locations for each event as short arrays.
- Keep each summary and explanation concise.
- Use plain ASCII characters.
- Use no more than 10 web searches or page opens. Do not delegate to subagents.

Set `topic` exactly to `{{TOPIC}}`, `window_start` exactly to `{{WINDOW_START}}`,
and `window_end` exactly to `{{WINDOW_END}}`. Return only the JSON object
described by the supplied schema. Do not modify local files.
