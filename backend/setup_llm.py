import os
import sys
from pathlib import Path

PROVIDERS = {
    "1": {
        "name": "火山引擎 豆包 (Doubao) - 免费",
        "desc": "字节跳动旗下，免费额度，国内速度快",
        "url": "https://console.volcengine.com/ark",
        "steps": [
            "1. 打开 https://console.volcengine.com/ark",
            "2. 注册/登录火山引擎账号",
            "3. 创建 API Key（API密钥管理 → 新建）",
            "4. 创建推理接入点（模型：doubao-1-5-pro-32k）",
            "5. 复制 API Key 和接入点 ID",
        ],
        "api_base": "https://ark.cn-beijing.volces.com/api/v3",
        "model": "doubao-1-5-pro-32k-250115",
    },
    "2": {
        "name": "DeepSeek - 极低价",
        "desc": "价格约为 GPT-4 的 1/30，国内可访问",
        "url": "https://platform.deepseek.com/",
        "steps": [
            "1. 打开 https://platform.deepseek.com/",
            "2. 注册/登录 DeepSeek 账号",
            "3. 充值 10 元（约可使用 5000+ 次分析）",
            "4. 在 API Keys 页面创建 Key",
        ],
        "api_base": "https://api.deepseek.com/v1",
        "model": "deepseek-chat",
    },
    "3": {
        "name": "Ollama - 完全免费（本地运行）",
        "desc": "本地运行大模型，无需联网，完全免费",
        "url": "https://ollama.com/",
        "steps": [
            "1. 安装 Ollama: https://ollama.com/download",
            "2. 运行: ollama pull qwen2.5:7b",
            "3. 等待模型下载完成（约 4GB）",
        ],
        "api_base": "http://localhost:11434/v1",
        "model": "qwen2.5:7b",
        "api_key": "ollama",
    },
    "4": {
        "name": "OpenAI / 兼容 API",
        "desc": "使用 OpenAI 官方或任何兼容 API",
        "url": "https://platform.openai.com/",
        "steps": [
            "1. 获取 API Key",
            "2. 如果使用代理/中转，需要自定义 API Base URL",
        ],
        "api_base": "https://api.openai.com/v1",
        "model": "gpt-4o",
    },
}


def main():
    print("=" * 60)
    print("  CompanyAnalyzer - LLM API 配置向导")
    print("=" * 60)
    print()
    print("请选择 LLM 提供商：")
    print()

    for key, provider in PROVIDERS.items():
        print(f"  [{key}] {provider['name']}")
        print(f"      {provider['desc']}")
        print()

    choice = input("请输入选项编号 (1-4): ").strip()
    if choice not in PROVIDERS:
        print("无效选项！")
        sys.exit(1)

    provider = PROVIDERS[choice]
    print()
    print(f"已选择: {provider['name']}")
    print()
    print("配置步骤：")
    for step in provider["steps"]:
        print(f"  {step}")
    print()

    if choice == "3":
        api_key = "ollama"
    else:
        api_key = input(f"请输入 API Key: ").strip()
        if not api_key:
            print("API Key 不能为空！")
            sys.exit(1)

    if choice == "4":
        custom_base = input(f"API Base URL (回车使用默认 {provider['api_base']}): ").strip()
        api_base = custom_base if custom_base else provider["api_base"]
        custom_model = input(f"模型名称 (回车使用默认 {provider['model']}): ").strip()
        model = custom_model if custom_model else provider["model"]
    else:
        api_base = provider["api_base"]
        model = provider["model"]

    env_path = Path(__file__).parent / ".env"
    lines = []
    if env_path.exists():
        lines = env_path.read_text(encoding="utf-8").splitlines()

    new_lines = []
    keys_to_set = {
        "LLM_PROVIDER": "openai",
        "OPENAI_API_KEY": api_key,
        "OPENAI_API_BASE": api_base,
        "OPENAI_MODEL": model,
    }
    set_keys = set()

    for line in lines:
        stripped = line.strip()
        if "=" in stripped and not stripped.startswith("#"):
            key = stripped.split("=", 1)[0].strip()
            if key in keys_to_set:
                new_lines.append(f"{key}={keys_to_set[key]}")
                set_keys.add(key)
                continue
        new_lines.append(line)

    for key, value in keys_to_set.items():
        if key not in set_keys:
            new_lines.append(f"{key}={value}")

    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")

    print()
    print("=" * 60)
    print("  配置完成！")
    print("=" * 60)
    print(f"  API Base: {api_base}")
    print(f"  Model:    {model}")
    print(f"  Key:      {api_key[:10]}..." if len(api_key) > 10 else f"  Key:      {api_key}")
    print(f"  保存到:   {env_path}")
    print()
    print("  现在可以启动服务: uvicorn app.main:app --host 0.0.0.0 --port 8000")
    print()


if __name__ == "__main__":
    main()
