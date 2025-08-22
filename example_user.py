"""
All this really does is se the user profile data and validation i would like to include local news but came into a few problems and need better 
sorting algorithm for that. this is the basic structure for the news letter though. 
"""

from dataclasses import dataclass
from typing import List, Optional

@dataclass

class UserProfile:
    first_name: str
    last_name: str
    location: Optional[str]
    interests: List[str]
    exclude: List[str]

    def full_name(self) -> str:
        '''give back full name'''
        return f"{self.first_name} {self.last_name}"

    def validate(self) -> bool:
        """
        Validate the user by checking that the interests and the exclude are lists.
        Return True or error
        """
        if not isinstance(self.interests, list) or not isinstance(self.exclude, list):
            raise ValueError("interests and exclude must be lists")
        return True
