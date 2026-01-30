from aiogram.fsm.state import State, StatesGroup

class ContentStates(StatesGroup):
    waiting_for_text = State()
    waiting_for_media = State()
    is_editing = State()

class GalleryStates(StatesGroup):
    waiting_for_caption = State()
    waiting_for_media = State()

class SuggestStates(StatesGroup):
    waiting_for_category = State()
    waiting_for_content = State()

class TicketStates(StatesGroup):
    waiting_for_text = State()
    waiting_for_reply = State()

class AdminStates(StatesGroup):
    waiting_for_broadcast = State()
    waiting_for_banner = State()
    waiting_for_admin_id = State()
