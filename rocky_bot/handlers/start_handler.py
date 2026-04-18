"""Flujo de registro (/start) con FSM."""
from __future__ import annotations

import json
import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from rocky_bot.services.llm_service import LLMService
from rocky_bot.services.user_profile import UserProfileService

logger = logging.getLogger(__name__)

router = Router(name="start")


class RegistrationStates(StatesGroup):
    waiting_for_fitness_level = State()
    waiting_for_age = State()
    waiting_for_fitness_goals = State()
    waiting_for_equipment = State()
    waiting_for_nutrition = State()
    waiting_for_finances = State()
    waiting_for_risk_tolerance = State()


@router.message(Command("start"))
async def start_command(
    message: Message,
    state: FSMContext,
    user_profile_service: UserProfileService,
) -> None:
    if not message.from_user:
        return
    user_id = message.from_user.id
    first_name = message.from_user.first_name or "campeón"
    username = message.from_user.username or first_name

    await user_profile_service.create_user_profile(
        user_id=user_id,
        username=username,
        first_name=first_name,
        last_name=message.from_user.last_name,
    )
    profile = await user_profile_service.get_user_profile(user_id)

    if profile and profile.get("profile_summary"):
        await message.answer(
            f"¡Ey campeón {first_name}! Ya te conozco. ¿Listo para otra ronda? "
            "Usa /entreno, /nutricion, /finanzas, /inversiones o /noticias."
        )
        await state.clear()
        return

    await message.answer(
        f"¡Ey {first_name}! Soy Rocky, tu coach personal. ¡Vamos a ponerte en forma! "
        "Para empezar, ¿cuál es tu nivel de fitness actual? "
        "(ej. principiante, intermedio, avanzado)"
    )
    await state.set_state(RegistrationStates.waiting_for_fitness_level)


@router.message(RegistrationStates.waiting_for_fitness_level)
async def process_fitness_level(message: Message, state: FSMContext) -> None:
    await state.update_data(fitness_level=(message.text or "").strip())
    await message.answer("¡Entendido! Ahora, ¿cuántos años tienes, slugger?")
    await state.set_state(RegistrationStates.waiting_for_age)


@router.message(RegistrationStates.waiting_for_age)
async def process_age(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text.isdigit() or not (5 <= int(text) <= 120):
        await message.answer("¡Eso no es una edad válida, campeón! Dime tu edad en números (5-120).")
        return
    await state.update_data(age=int(text))
    await message.answer(
        "¡Bien! Ahora, ¿cuáles son tus objetivos de fitness? "
        "(perder grasa, ganar músculo, mantenerte en forma, preparar maratón...)"
    )
    await state.set_state(RegistrationStates.waiting_for_fitness_goals)


@router.message(RegistrationStates.waiting_for_fitness_goals)
async def process_fitness_goals(message: Message, state: FSMContext) -> None:
    await state.update_data(fitness_goals=(message.text or "").strip())
    await message.answer(
        "¡Entendido! ¿Qué equipamiento tienes disponible para entrenar? "
        "(mancuernas, bandas, peso corporal, acceso a gym...)"
    )
    await state.set_state(RegistrationStates.waiting_for_equipment)


@router.message(RegistrationStates.waiting_for_equipment)
async def process_equipment(message: Message, state: FSMContext) -> None:
    await state.update_data(equipment=(message.text or "").strip())
    await message.answer(
        "¡Perfecto! Ahora cuéntame de tu nutrición actual: "
        "¿cómo comes normalmente? ¿Eres estricto o improvisas?"
    )
    await state.set_state(RegistrationStates.waiting_for_nutrition)


@router.message(RegistrationStates.waiting_for_nutrition)
async def process_nutrition(message: Message, state: FSMContext) -> None:
    await state.update_data(nutrition=(message.text or "").strip())
    await message.answer(
        "¡Eso es! Hablemos de finanzas: ¿tienes deudas, ahorros, metas concretas?"
    )
    await state.set_state(RegistrationStates.waiting_for_finances)


@router.message(RegistrationStates.waiting_for_finances)
async def process_finances(message: Message, state: FSMContext) -> None:
    await state.update_data(finances=(message.text or "").strip())
    await message.answer(
        "¡Último asalto! ¿Cuál es tu tolerancia al riesgo en inversiones? "
        "(baja, moderada, alta)"
    )
    await state.set_state(RegistrationStates.waiting_for_risk_tolerance)


@router.message(RegistrationStates.waiting_for_risk_tolerance)
async def process_risk_tolerance(
    message: Message,
    state: FSMContext,
    llm_service: LLMService,
    user_profile_service: UserProfileService,
) -> None:
    if not message.from_user:
        return
    await state.update_data(risk_tolerance=(message.text or "").strip())
    data = await state.get_data()
    user_id = message.from_user.id
    first_name = message.from_user.first_name or "campeón"

    summary_prompt = (
        f"El usuario {first_name} tiene {data.get('age')} años y un nivel de fitness "
        f"{data.get('fitness_level')}. "
        f"Objetivos: {data.get('fitness_goals')}. "
        f"Equipamiento: {data.get('equipment')}. "
        f"Nutrición: {data.get('nutrition')}. "
        f"Finanzas: {data.get('finances')}. "
        f"Tolerancia al riesgo: {data.get('risk_tolerance')}. "
        "Genera un resumen breve y motivador estilo Rocky Balboa, con puntos fuertes, "
        "áreas de mejora y una frase final que dé garra."
    )

    objectives = {
        "age": data.get("age"),
        "fitness_level": data.get("fitness_level"),
        "fitness_goals": data.get("fitness_goals"),
        "equipment": data.get("equipment"),
        "nutrition": data.get("nutrition"),
        "finances": data.get("finances"),
    }

    try:
        # Perfil mínimo para que el LLM tenga contexto
        minimal_profile = {
            "first_name": first_name,
            "objectives": objectives,
            "risk_tolerance": data.get("risk_tolerance"),
        }
        profile_summary = await llm_service.get_rocky_response(
            summary_prompt, minimal_profile
        )
        await user_profile_service.update_user_profile(
            user_id,
            profile_summary=profile_summary,
            objectives=json.dumps(objectives, ensure_ascii=False),
            risk_tolerance=data.get("risk_tolerance"),
        )
        await message.answer(
            f"¡Listo, campeón! Tu perfil está grabado. Aquí va tu resumen:\n\n{profile_summary}\n\n"
            "Comandos disponibles: /entreno, /nutricion, /finanzas, /inversiones, /noticias, /voz, /conectar_fit."
        )
    except Exception as exc:
        logger.exception("Error generando resumen de perfil: %s", exc)
        # Guardamos al menos los datos crudos para no perderlos.
        await user_profile_service.update_user_profile(
            user_id,
            objectives=json.dumps(objectives, ensure_ascii=False),
            risk_tolerance=data.get("risk_tolerance"),
        )
        await message.answer(
            "¡Uhm, tuve un problemilla generando el resumen, slugger! "
            "Pero tus datos están salvados. Prueba /entreno o /nutricion."
        )
    finally:
        await state.clear()
