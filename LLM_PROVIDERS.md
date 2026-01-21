# LLM Provider Configuration

This Resume Coach supports multiple LLM providers to give you flexibility when your API quota is exhausted.

## Available Providers

### 1. Google Gemini (Default)
- **Model**: gemini-2.5-flash
- **Setup**: Add your API key to `.env`:
  ```
  LLM_PROVIDER=google
  GEMINI_API_KEY=your_api_key_here
  ```
- **Cost**: Free tier with usage limits
- **Quality**: High-quality responses

### 2. Puter
- **Setup**: Add your Puter API key to `.env`:
  ```
  LLM_PROVIDER=puter
  PUTER_API_KEY=your_puter_api_key
  PUTER_API_ENDPOINT=https://api.puter.com/v1/chat/completions
  ```
- **Cost**: Check Puter's pricing
- **Quality**: Varies by model

## Switching Providers

### Via Configuration (.env)
Edit the `.env` file and change:
```
LLM_PROVIDER=google  # or puter
```

### Via Streamlit UI
1. Click the ⚙️ **Settings** button in the top-right
2. Select your preferred provider from the dropdown
3. Reload the app to apply changes

## Environment Variables

```dotenv
# Provider selection
LLM_PROVIDER=google  # Options: google, puter

# Google API
GEMINI_API_KEY=your_key_here

# Puter API
PUTER_API_KEY=your_key_here
PUTER_API_ENDPOINT=https://api.puter.com/v1/chat/completions

# Model configuration
LLM_MODEL=gemini-2.5-flash  # For Google: gemini-2.5-flash, gemini-1.5-flash, etc.
LLM_TEMPERATURE=0.3
```

## Troubleshooting

**Error: "GEMINI_API_KEY not found"**
- You selected Google provider but didn't set the API key
- Get a free key at: https://aistudio.google.com

**Error: "PUTER_API_KEY not found"**
- You selected Puter provider but didn't set the API key
- Get your key at: https://puter.com

**Provider not changing**
- Streamlit caches imports. Reload the app completely
- Clear browser cache and refresh

## Cost Optimization Tips

1. **Use Puter** if you have a generous free quota
2. **Batch your requests** - Run all analysis in one session
3. **Monitor API usage** regularly
4. **Use temperature=0.3** for consistent, cheaper responses
5. **Set appropriate max_tokens** based on your needs
