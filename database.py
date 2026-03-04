import firebase_admin
from firebase_admin import credentials, firestore
from models import Birthday
from config import config
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


class BirthdayDatabase:
    def __init__(self):
        if not firebase_admin._apps:
            cred = credentials.Certificate(config.firebase_credentials_path)
            firebase_admin.initialize_app(cred)
        
        self.db = firestore.client()
        self.collection_name = 'birthdays'

    def get_birthday_by_id(self, birthday_id: str) -> Optional[Birthday]:
        """Get a birthday record by ID"""
        try:
            doc = self.db.collection(self.collection_name).document(birthday_id).get()
            if doc.exists:
                data = doc.to_dict()
                data['id'] = doc.id
                return Birthday(**data)
            return None
        except Exception as e:
            logger.error(f"Error getting birthday by ID {birthday_id}: {e}")
            return None

    def get_birthdays_by_chat_id(self, chat_id: int) -> List[Birthday]:
        """Get all birthday records for a specific chat ID"""
        try:
            docs = (
                self.db.collection(self.collection_name)
                .where('chat_id', '==', chat_id)
                .stream()
            )
            
            birthdays = []
            for doc in docs:
                data = doc.to_dict()
                data['id'] = doc.id
                birthdays.append(Birthday(**data))
            
            return birthdays
        except Exception as e:
            logger.error(f"Error getting birthdays for chat ID {chat_id}: {e}")
            return []

    def get_todays_birthdays(self) -> List[Birthday]:
        """Get all active birthday records for today"""
        from datetime import datetime
        
        today = datetime.now().strftime('%m-%d')  # Format: MM-DD
        
        try:
            docs = (
                self.db.collection(self.collection_name)
                .where('active', '==', True)
                .stream()
            )
            
            todays_birthdays = []
            for doc in docs:
                data = doc.to_dict()
                data['id'] = doc.id
                birthday = Birthday(**data)
                
                # Check if day and month match today
                if birthday.birth_date[5:] == today:  # Extract MM-DD from YYYY-MM-DD
                    todays_birthdays.append(birthday)
            
            return todays_birthdays
        except Exception as e:
            logger.error(f"Error getting today's birthdays: {e}")
            return []

    def add_birthday(self, full_name: str, birth_date: str, chat_id: int) -> Optional[str]:
        """Add a new birthday record"""
        try:
            birthday = Birthday(
                id=str(Birthday.generate_id_if_empty(None)),
                full_name=full_name,
                birth_date=birth_date,
                chat_id=chat_id
            )
            
            doc_ref = self.db.collection(self.collection_name).document(birthday.id)
            doc_ref.set({
                'full_name': birthday.full_name,
                'birth_date': birthday.birth_date,
                'chat_id': birthday.chat_id,
                'notify_time': birthday.notify_time,
                'active': birthday.active
            })
            
            return birthday.id
        except Exception as e:
            logger.error(f"Error adding birthday: {e}")
            return None

    def update_birthday(self, birthday_id: str, **kwargs) -> bool:
        """Update a birthday record"""
        try:
            update_data = {}
            for key, value in kwargs.items():
                if hasattr(Birthday, key):
                    update_data[key] = value
            
            doc_ref = self.db.collection(self.collection_name).document(birthday_id)
            doc_ref.update(update_data)
            
            return True
        except Exception as e:
            logger.error(f"Error updating birthday {birthday_id}: {e}")
            return False

    def delete_birthday(self, birthday_id: str) -> bool:
        """Delete a birthday record"""
        try:
            self.db.collection(self.collection_name).document(birthday_id).delete()
            return True
        except Exception as e:
            logger.error(f"Error deleting birthday {birthday_id}: {e}")
            return False

    def birthday_exists(self, full_name: str, birth_date: str, chat_id: int) -> bool:
        """Check if a birthday record already exists for this name, date, and chat"""
        try:
            docs = (
                self.db.collection(self.collection_name)
                .where('full_name', '==', full_name)
                .where('birth_date', '==', birth_date)
                .where('chat_id', '==', chat_id)
                .limit(1)
                .stream()
            )
            
            for _ in docs:
                return True
            return False
        except Exception as e:
            logger.error(f"Error checking if birthday exists: {e}")
            return False