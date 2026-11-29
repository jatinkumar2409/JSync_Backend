import traceback
import asyncio
from fastapi import APIRouter, HTTPException
from google import genai
from google.genai import types
import os
from dotenv import load_dotenv
from data.schemas.AiRequestDTO import AiRequestDTO
import json
load_dotenv()
ask_ai_router = APIRouter()
from data.helpers.system_prompt import system_prompt
# client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# @ask_ai_router.post("/ask_ai")
# async def ask_ai(ai_request: AiRequestDTO):
#     print(f"The message is {ai_request.message}")
#     try:
#         user_message = ai_request.message  # adjust field name as per your DTO
#         tasks = ai_request.tasks           # adjust field name as per your DTO

#         tasks_json = json.dumps([task.model_dump(mode="json") for task in tasks])

#         contents = f"""
#         USER MESSAGE:
#         {user_message}

#         CURRENT TASKS (Context - only use if relevant):
#         {tasks_json}
#         """

#         response = await asyncio.to_thread(
#             client.models.generate_content,
#             model="gemini-flash-latest",
#             contents=contents,
#             config=types.GenerateContentConfig(
#                 system_instruction=system_prompt
#             )
#         )
#         text = response.text.strip()
#         return {"response": text}
#     except Exception as e:
#         traceback.print_exc()
#         raise HTTPException(status_code=500, detail=str(e))