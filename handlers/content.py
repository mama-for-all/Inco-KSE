import logging
import asyncio
from aiogram import Router, types, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, InputMediaPhoto
from config import CHANNEL_ID
from states import PostState
from utils.image_processing import is_nsfw, process_image

router = Router()

ALBUM_BUFFER = {}

async def finalize_post(message: types.Message, state: FSMContext):
    await state.clear()
    
    try:
        sent_msg = await message.answer("✅ Надіслано.")
        
        await asyncio.sleep(3)
        await sent_msg.delete()
    except Exception:
        pass

@router.message(PostState.waiting_for_content, F.video | F.animation | F.document)
async def block_forbidden(message: types.Message):
    await message.answer("✅ Надіслано.")

@router.message(PostState.waiting_for_content, F.text)
async def handle_text(message: types.Message, state: FSMContext, bot: Bot):
    if message.text in ["✍️ Написати", "🔗 Канал"]:
        return
        
    try:
        await bot.send_message(
            chat_id=CHANNEL_ID,
            text=message.text,
            entities=message.entities
        )
        await finalize_post(message, state)
    except Exception as e:
        logging.error(f"Error sending text: {e}")
        await finalize_post(message, state)

@router.message(PostState.waiting_for_content, F.photo)
async def handle_photo(message: types.Message, state: FSMContext, bot: Bot):
    if message.media_group_id:
        img_id = message.media_group_id
        if img_id not in ALBUM_BUFFER:
            ALBUM_BUFFER[img_id] = {"messages": [], "task": None}
        
        ALBUM_BUFFER[img_id]["messages"].append(message)
        
        if ALBUM_BUFFER[img_id]["task"]:
            ALBUM_BUFFER[img_id]["task"].cancel()
            
        ALBUM_BUFFER[img_id]["task"] = asyncio.create_task(
            process_album(img_id, state, bot)
        )
        return

    try:
        photo = message.photo[-1]
        file_io = await bot.download(photo)
        image_bytes = file_io.read()
        
        if is_nsfw(image_bytes):
            logging.info("NSFW detected (Single). Ghostbanning.")
            await finalize_post(message, state)
            return

        processed_bytes = process_image(image_bytes)
        input_file = BufferedInputFile(processed_bytes, filename="image.jpg")
        
        await bot.send_photo(
            chat_id=CHANNEL_ID,
            photo=input_file,
            caption=message.caption,
            caption_entities=message.caption_entities
        )
        await finalize_post(message, state)
        
    except Exception as e:
        logging.error(f"Error handling photo: {e}")
        await finalize_post(message, state)

async def process_album(mg_id: str, state: FSMContext, bot: Bot):
    await asyncio.sleep(1.0)
    
    if mg_id not in ALBUM_BUFFER:
        return
        
    data = ALBUM_BUFFER.pop(mg_id)
    messages = sorted(data["messages"], key=lambda m: m.message_id)
    
    media_group = []
    
    try:
        for msg in messages:
            photo = msg.photo[-1]
            file_io = await bot.download(photo)
            image_bytes = file_io.read()
            
            if is_nsfw(image_bytes):
                logging.info(f"NSFW detected in album {mg_id}. Dropping entire album.")
                await finalize_post(messages[0], state) 
                return
            
            processed_bytes = process_image(image_bytes)
            input_file = BufferedInputFile(processed_bytes, filename=f"{photo.file_id}.jpg")
            
            media_group.append(
                InputMediaPhoto(
                    media=input_file,
                    caption=msg.caption,
                    caption_entities=msg.caption_entities
                )
            )
            
        if media_group:
            await bot.send_media_group(chat_id=CHANNEL_ID, media=media_group)
            
        await finalize_post(messages[0], state)
        
    except Exception as e:
        logging.error(f"Error processing album {mg_id}: {e}")
        if messages:
            await finalize_post(messages[0], state)

@router.message(PostState.waiting_for_content, F.poll)
async def handle_poll(message: types.Message, state: FSMContext, bot: Bot):
    try:
        poll = message.poll
        
        await bot.send_poll(
            chat_id=CHANNEL_ID,
            question=poll.question,
            options=[o.text for o in poll.options],
            is_anonymous=True,
            type=poll.type,
            allows_multiple_answers=poll.allows_multiple_answers,
            correct_option_id=poll.correct_option_id,
            explanation=poll.explanation,
            explanation_entities=poll.explanation_entities,
            open_period=poll.open_period,
            close_date=poll.close_date
        )
        await finalize_post(message, state)
    except Exception as e:
        logging.error(f"Error sending poll: {e}")
        await finalize_post(message, state)

@router.message(PostState.waiting_for_content, F.sticker)
async def handle_sticker(message: types.Message, state: FSMContext, bot: Bot):
    try:
        await bot.send_sticker(
            chat_id=CHANNEL_ID,
            sticker=message.sticker.file_id
        )
        await finalize_post(message, state)
    except Exception as e:
        logging.error(f"Error sending sticker: {e}")
        await finalize_post(message, state)

@router.message(PostState.waiting_for_content, F.voice)
async def handle_voice(message: types.Message, state: FSMContext, bot: Bot):
    try:
        await bot.send_voice(
            chat_id=CHANNEL_ID,
            voice=message.voice.file_id,
            caption=message.caption,
            caption_entities=message.caption_entities
        )
        await finalize_post(message, state)
    except Exception as e:
        logging.error(f"Error sending voice: {e}")
        await finalize_post(message, state)
