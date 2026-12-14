# open-webui-sinogate

Official **[Open WebUI](https://openwebui.com)** Pipe for **[SinoGate](https://sinogate.ai)** (Overseas · USD · Stripe) and **[深空渡 Shenkongdu](https://shenkongdu.com)** (China · CNY · Alipay / WeChat Pay).

## Features

- **Live Model Discovery**: Automatically lists all available flagship LLMs (`DeepSeek-V4.1-Flash`, `Qwen4-Max`, `GLM-5.4`, `Kimi-K3.1-Pro`, `MiniMax-M3`) from `/v1/models`.
- **Native Reasoning Tags**: Streams `reasoning_content` inside `<think>...</think>` blocks for Open WebUI's collapsible thinking UI.
- **Built-in Seedream Image Generation**: Select `dola-seedream-5-5-261028` or `qwen-image-3.0-pro` directly in chat to generate inline images.
- **One-Click Dual-Site Switch**: Choose `overseas` (`api.sinogate.ai`) or `domestic` (`api.shenkongdu.com`) in Pipe Valves.

## Installation

1. In Open WebUI, open **Admin Panel → Functions → + Add Function**.
2. Copy the contents of [`sinogate_pipe.py`](./sinogate_pipe.py) and click **Save**.
3. Toggle the Function **ON**, click the gear icon (**Valves**), and set:
   - `SITE`: `overseas` (or `domestic` for 深空渡)
   - `API_KEY`: your `sk-sg-...` key from [sinogate.ai/app/keys](https://sinogate.ai/app/keys) (or [shenkongdu.com/app/keys](https://shenkongdu.com/app/keys))

## License

MIT
