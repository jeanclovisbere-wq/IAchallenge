# sanka_app/agents/vocal.py
import datetime
import json
from typing import Dict, Any, List, Optional


def run_vocal_agent(
    client: Any,
    query: str,
    params: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Agent Vocal - Gère les interactions vocales.
    
    Args:
        client: Client Google Gemini (ou None)
        query: La question de l'utilisateur
        params: Paramètres (language, persona, etc.)
    
    Returns:
        dict: Réponse vocale
    """
    if params is None:
        params = {}
    
    language = params.get("language", "Français")
    persona = params.get("persona", "citizen")
    
    print(f"[Vocal] Traitement de la requête vocale: {query[:100]}...")
    
    # Récupérer les données structurées si disponibles
    structured_data = params.get("structured_data", [])
    
    # Si pas de client Gemini
    if client is None:
        return {
            "answerText": generate_vocal_fallback(query, language, persona),
            "detectedLanguage": language,
            "isSimulated": True,
            "timestamp": datetime.datetime.now().isoformat() + "Z"
        }
    
    # Construction du prompt vocal
    prompt = build_vocal_prompt(query, language, persona, structured_data)
    
    system_instruction = """
    Tu es l'Agent Vocal de deNOUS AI.
    Tu réponds aux questions vocales de manière naturelle et chaleureuse.
    Tu es spécialisé dans les sujets africains : culture, agriculture, santé, éducation.
    Adapte ton ton pour qu'il soit conversationnel et accessible.
    """
    
    try:
        from google.genai import types
        
        response = client.models.generate_content(
            model="gemini-2.0-flash-exp",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.4,
            ),
        )
        
        answer_text = response.text or "Je n'ai pas la réponse à cette question."
        
        return {
            "answerText": answer_text,
            "detectedLanguage": language,
            "isSimulated": False,
            "timestamp": datetime.datetime.now().isoformat() + "Z"
        }
    
    except Exception as e:
        print(f"[Vocal] Erreur: {e}")
        return {
            "answerText": "Je n'ai pas la réponse à cette question.",
            "detectedLanguage": language,
            "isSimulated": True,
            "error": str(e),
            "timestamp": datetime.datetime.now().isoformat() + "Z"
        }


def build_vocal_prompt(query: str, language: str, persona: str, structured_data: List[Dict[str, Any]]) -> str:
    """Construit le prompt pour une réponse vocale."""
    structured_summary = json.dumps(structured_data, ensure_ascii=False, indent=2) if structured_data else "Aucune information structurée disponible."
    
    return f"""
Tu es l'Agent Vocal de deNOUS AI. Tu réponds aux questions vocales.

Question de l'utilisateur : "{query}"
Langue : {language}
Persona : {persona}

Utilise ces informations pour enrichir ta réponse :
{structured_summary}

Répond de manière naturelle, chaleureuse et conversationnelle, comme si tu parlais à un ami.
Si tu n'as pas la réponse, dis-le honnêtement.
"""


def generate_vocal_fallback(query: str, language: str, persona: str) -> str:
    """Génère une réponse vocale de fallback."""
    return f"Je comprends votre question sur : {query[:100]}. Malheureusement, je ne dispose pas de connexion à l'IA pour vous répondre en ce moment. Veuillez réessayer plus tard."