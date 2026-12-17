# Make.com Blueprints, Modules, Filters & Error Handlers

## Blueprint JSON Structure

```json
{
  "name": "Scenario Name",
  "flow": [
    {
      "id": 1,
      "module": "gateway:CustomWebHook",
      "version": 1,
      "parameters": {
        "hook": 12345,
        "maxResults": 1
      },
      "mapper": {},
      "metadata": {
        "designer": {"x": 0, "y": 0}
      }
    },
    {
      "id": 2,
      "module": "builtin:BasicRouter",
      "version": 1,
      "routes": [
        {
          "flow": [
            {
              "id": 3,
              "module": "http:ActionSendData",
              "version": 3,
              "parameters": {},
              "mapper": {
                "url": "https://api.example.com",
                "method": "POST",
                "body": "{{1.body}}"
              },
              "filter": {
                "name": "Route 1 Filter",
                "conditions": [[{
                  "a": "{{1.type}}",
                  "b": "webhook",
                  "o": "text:equal"
                }]]
              }
            }
          ]
        }
      ]
    }
  ],
  "metadata": {
    "version": 1,
    "scenario": {"roundtrips": 1, "maxErrors": 3}
  }
}
```

## Key Module Names

| Module ID | Purpose |
|-----------|---------|
| `gateway:CustomWebHook` | Webhook trigger |
| `builtin:BasicRouter` | Router (multiple routes) |
| `builtin:BasicFeeder` | Iterator (loop over array) |
| `builtin:BasicAggregator` | Array aggregator |
| `http:ActionSendData` | HTTP request |
| `json:ParseJSON` | Parse JSON string |
| `json:TransformToJSON` | Stringify to JSON |
| `airtable2:ActionSearchRecords` | Airtable search |
| `airtable2:ActionCreateRecord` | Airtable create |
| `airtable2:ActionUpdateRecord` | Airtable update |
| `openai-gpt-3:CreateCompletion` | OpenAI chat completion |
| `google:ActionSendEmail` | Gmail send |
| `tools:SetVariable` | Set variable |
| `tools:SetMultipleVariables` | Set multiple variables |
| `util:FunctionSleep` | Sleep/delay |

## Blueprint Expression Syntax

```text
{{1.body}}                         — output of module 1, field "body"
{{2.data.name}}                    — nested field access
{{ifempty(1.value; "default")}}    — fallback
{{lower(1.currency)}}              — string functions
{{formatDate(1.date; "YYYY-MM-DD")}} — date formatting
{{parseDate(1.date; "DD/MM/YYYY")}}  — date parsing
{{toNumber(1.amount)}}             — type conversion
{{length(1.items)}}                — array length
{{emptystring}}                    — empty string constant
```

## Router Filters

```json
{
  "filter": {
    "name": "Has date",
    "conditions": [
      [
        {"a": "{{1.date}}", "o": "exists"},
        {"a": "{{1.type}}", "b": "invoice", "o": "text:equal"}
      ]
    ]
  }
}
```

Conditions are `AND` within inner arrays, `OR` between outer arrays.

Operators: `text:equal`, `text:notEqual`, `text:contain`, `text:startsWith`, `number:equal`, `number:greater`, `exists`, `notExist`, `array:contain`.

## Error Handlers

```json
{
  "id": 5,
  "module": "http:ActionSendData",
  "onerror": [
    {
      "id": 6,
      "module": "builtin:Ignore",
      "version": 1
    }
  ]
}
```

Error handler types: `builtin:Ignore`, `builtin:Resume`, `builtin:Rollback`, `builtin:Break`, `builtin:Commit`.
