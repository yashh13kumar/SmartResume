"""
LLM Provider wrapper with auto-fallback
- Google Gemini: Primary (free tier)
- Groq: Fallback if Gemini fails (free, very generous limits, fast)
"""
import os
from typing import Optional
from dotenv import load_dotenv
from google import genai

load_dotenv()

class LLMProvider:
    """Unified interface for LLM providers with fallback"""
    
    def __init__(self, provider: Optional[str] = None, model: Optional[str] = None):
        """
        Initialize LLM Provider with fallback support
        
        Args:
            provider: 'google' or 'groq' (default: 'google', fallback to 'groq')
            model: Model name (default from env: LLM_MODEL)
        """
        # Try to get provider from Streamlit session state first, then environment
        try:
            import streamlit as st
            if "llm_provider" in st.session_state:
                provider = provider or st.session_state.llm_provider
        except:
            pass
        
        self.primary_provider = provider or os.getenv("LLM_PROVIDER", "google").lower()
        self.model = model or os.getenv("LLM_MODEL", "gemini-2.5-flash")
        self.groq_model = os.getenv("GROQ_MODEL", "mixtral-8x7b-32768")
        
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.groq_api_key = os.getenv("GROQ_API_KEY")
        
        if self.primary_provider == "google" and not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in .env")
        if self.primary_provider == "groq" and not self.groq_api_key:
            raise ValueError("GROQ_API_KEY not found in .env. Get free key at https://console.groq.com")
    
    def generate_content(self, prompt: str, temperature: float = 0.3, max_tokens: int = 1500) -> str:
        """
        Generate content with automatic fallback from Google to Groq
        
        Args:
            prompt: The prompt to send to the LLM
            temperature: Temperature parameter (0.0-1.0)
            max_tokens: Maximum tokens in response
            
        Returns:
            Generated text response
        """
        # Try primary provider first
        if self.primary_provider == "google":
            try:
                return self._generate_google(prompt, temperature, max_tokens)
            except Exception as e:
                # If Google fails, log warning and fallback to Groq
                import sys
                print(f"⚠️ Google Gemini failed: {str(e)[:100]}... Falling back to Groq", file=sys.stderr)
                if self.groq_api_key:
                    try:
                        return self._generate_groq(prompt, temperature, max_tokens)
                    except Exception as groq_error:
                        raise RuntimeError(f"Both Google and Groq failed. Google: {str(e)}, Groq: {str(groq_error)}")
                else:
                    raise RuntimeError(f"Google failed and no Groq API key configured. Error: {str(e)}")
        
        elif self.primary_provider == "groq":
            return self._generate_groq(prompt, temperature, max_tokens)
        
        else:
            raise ValueError(f"Unknown LLM provider: {self.primary_provider}")
    
    def _generate_google(self, prompt: str, temperature: float, max_tokens: int) -> str:
        """Generate content using Google Gemini API"""
        try:
            client = genai.Client(api_key=self.api_key)
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
                config={
                    "temperature": temperature,
                    "max_output_tokens": max_tokens,
                }
            )
            return response.text
        except Exception as e:
            raise RuntimeError(f"Google API error: {str(e)}")
    
    def _generate_groq(self, prompt: str, temperature: float, max_tokens: int) -> str:
        """Generate content using Groq API - FREE, FAST, and GENEROUS limits"""
        try:
            from groq import Groq
            
            client = Groq(api_key=self.groq_api_key)
            response = client.chat.completions.create(
                model=self.groq_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content
        except Exception as e:
            raise RuntimeError(f"Groq API error: {str(e)}")

def get_llm_provider(provider: Optional[str] = None) -> LLMProvider:
    """Factory function to get LLM provider instance"""
    return LLMProvider(provider)
