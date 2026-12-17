# Make-to-n8n Migration Mapping

## Module Mapping

| Make Module | n8n Equivalent | Notes |
|-------------|---------------|-------|
| `gateway:CustomWebHook` | Webhook node | Path naming differs |
| `builtin:BasicRouter` | Switch / If node | Use Switch for >2 routes |
| `builtin:BasicFeeder` | Split In Batches / Loop | Different iteration model |
| `builtin:BasicAggregator` | Merge node (Append) | Or Code node for complex grouping |
| `http:ActionSendData` | HTTP Request node | Direct mapping |
| `json:ParseJSON` | Not needed (auto) | n8n auto-parses JSON payloads |
| `airtable2:*` | Airtable node | Credential re-link required |
| `openai-gpt-3:*` | OpenAI node | Model parameter mapping |
| `google:ActionSendEmail` | Gmail node | Credential re-link required |
| `tools:SetVariable` | Set node | Direct mapping |
| `util:FunctionSleep` | Wait node | Direct mapping |

## Expression Mapping

| Make | n8n |
|------|-----|
| `{{1.body}}` | `{{ $('Node Name').item.json.body }}` |
| `{{ifempty(1.x; "y")}}` | `{{ $json.x \|\| "y" }}` |
| `{{lower(1.x)}}` | `{{ $json.x.toLowerCase() }}` |
| `{{formatDate(1.d; "YYYY-MM-DD")}}` | `{{ DateTime.fromISO($json.d).toFormat('yyyy-MM-dd') }}` |
| `{{length(1.arr)}}` | `{{ $json.arr.length }}` |
