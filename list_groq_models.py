#!/usr/bin/env python3
"""List available Groq models"""

import os
from dotenv import load_dotenv

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    print("❌ GROQ_API_KEY not found")
    exit(1)

try:
    from groq import Groq
    
    client = Groq(api_key=groq_api_key)
    
    print("=" * 60)
    print("Available Groq Models")
    print("=" * 60)
    
    models = client.models.list()
    
    for model in models.data:
        print(f"\n✓ {model.id}")
        if hasattr(model, 'owned_by'):
            print(f"  Owner: {model.owned_by}")
        if hasattr(model, 'created'):
            print(f"  Created: {model.created}")
    
    print("\n" + "=" * 60)
    
except Exception as e:
    print(f"❌ Error: {str(e)}")
    import traceback
    traceback.print_exc()
