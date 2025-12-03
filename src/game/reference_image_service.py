import base64
import json
import os
from typing import List, Dict
import openai


async def categorize_reference_images(
    image_urls: List[str],
    prompt_user: str,
    template_type: str
) -> Dict[str, List[Dict]]:
    """
    Categoriza imágenes de referencia según el prompt usando visión de GPT-4.

    Args:
        image_urls: Lista de URLs de imágenes cargadas en storage
        prompt_user: Prompt del usuario para el juego
        template_type: Tipo de plantilla seleccionada

    Returns:
        Diccionario con imágenes categorizadas:
        {
            "characters": [{"url": "...", "name": "...", "description": "..."}],
            "objects": [{"url": "...", "name": "...", "description": "..."}],
            "scenarios": [{"url": "...", "name": "...", "description": "..."}],
            "logos": [{"url": "...", "name": "...", "description": "..."}],
            "uncategorized": [{"url": "...", "description": "..."}]
        }
    """

    if not image_urls:
        return {
            "characters": [],
            "objects": [],
            "scenarios": [],
            "logos": [],
            "uncategorized": []
        }

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not configured")

    client = openai.AsyncOpenAI(api_key=api_key)

    # Construir el mensaje con las imágenes
    content = [
        {
            "type": "text",
            "text": f"""Analiza las siguientes imágenes de referencia para un juego interactivo.

Contexto del juego:
- Prompt del usuario: {prompt_user}
- Tipo de plantilla: {template_type}

Categoriza CADA imagen en una de estas categorías y devuelve un JSON válido:
1. "character": Un personaje del juego (personas, criaturas, seres)
2. "object": Objetos pequeños o medianos (armas, herramientas, items, decoraciones)
3. "scenario": Escenarios, locaciones, fondos, ambientes completos
4. "logo": Logos, iconos, símbolos, diseños de UI
5. "uncategorized": Si no se puede categorizar claramente

Para cada imagen, proporciona:
- category: La categoría asignada
- name: Un nombre descriptivo corto (máx 50 caracteres)
- description: Descripción detallada de qué se ve (máx 200 caracteres)

Devuelve SOLO un JSON válido sin markdown ni explicaciones adicionales:
[
  {{
    "index": 0,
    "category": "character|object|scenario|logo|uncategorized",
    "name": "nombre",
    "description": "descripción"
  }}
]"""
        }
    ]

    # Agregar URLs de imágenes
    for url in image_urls:
        content.append({
            "type": "image_url",
            "image_url": {
                "url": url,
                "detail": "low"
            }
        })

    try:
        response = await client.messages.create(
            model="gpt-4-turbo",
            max_tokens=2000,
            messages=[
                {
                    "role": "user",
                    "content": content
                }
            ]
        )

        # Parsear respuesta
        response_text = response.content[0].text

        # Limpiar markdown si existe
        if response_text.startswith("```"):
            response_text = response_text.split("```")[1]
            if response_text.startswith("json"):
                response_text = response_text[4:]

        categorized_data = json.loads(response_text)

        # Organizar resultados por categoría
        result = {
            "characters": [],
            "objects": [],
            "scenarios": [],
            "logos": [],
            "uncategorized": []
        }

        for item in categorized_data:
            idx = item.get("index", 0)
            if idx < len(image_urls):
                category = item.get("category", "uncategorized").lower()
                image_url = image_urls[idx]

                entry = {
                    "url": image_url,
                    "name": item.get("name", "Sin nombre"),
                    "description": item.get("description", "")
                }

                # Mapear categorías a las claves del diccionario
                if category == "character":
                    result["characters"].append(entry)
                elif category == "object":
                    result["objects"].append(entry)
                elif category == "scenario":
                    result["scenarios"].append(entry)
                elif category == "logo":
                    result["logos"].append(entry)
                else:
                    result["uncategorized"].append(entry)

        return result

    except json.JSONDecodeError as e:
        print(f"Error parsing GPT response: {e}")
        # Si falla el parsing, devolver todas como uncategorized
        return {
            "characters": [],
            "objects": [],
            "scenarios": [],
            "logos": [],
            "uncategorized": [
                {"url": url, "description": "No categorizado"}
                for url in image_urls
            ]
        }
    except Exception as e:
        print(f"Error categorizing images: {e}")
        raise Exception(f"Error categorizing reference images: {str(e)}")

