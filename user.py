"""Iwin: user accounts, passwords and sessions."""
from dataclasses import dataclass
from common import required

ROLES = {'employee', 'HRStaff', 'admin'}

@dataclass
class User:
    emp_id: str
    username: str
    password: str
    role: str
    active: bool = True

class UserManager:
    def __init__(self, employees):
        self.employees = employees
        self.users = {}
        self.current_user = None

    def create_user(self, emp_id, username, password, role):
        self.employees.require_employee(emp_id, active=True)
        username = required(username, 'Username')
        if emp_id in self.users or any(u.username.casefold()==username.casefold() for u in self.users.values()):
            raise ValueError('Employee already has an account or username is taken')
        if role not in ROLES:
            raise ValueError('Invalid role')
        if len(password) < 8:
            raise ValueError('Password must have at least 8 characters')
        user = User(emp_id, username, password, role)
        self.users[emp_id] = user
        return user
    
    def log_in(self, username, password):
        self.log_out()
        user = next((u for u in self.users.values() if u.username.casefold()==username.strip().casefold()), None)
        if user and user.active and self.employees.require_employee(user.emp_id).active:
            if user.password == password:
                self.current_user = user
                return user
        raise ValueError('Invalid username or password, or inactive account')
    
    def log_out(self):
        self.current_user = None

    def check_role(self):
        return self.current_user.role if self.current_user else None
    
    def _last_admin(self, user):
        return user.active and user.role=='admin' and sum(u.active and u.role=='admin' for u in self.users.values()) == 1
    
    def assign_role(self, emp_id, role):
        user = self.users[emp_id]
        if role not in ROLES:
            raise ValueError('Invalid role')
        if role != 'admin' and self._last_admin(user):
            raise ValueError('Cannot remove last active admin')
        user.role = role
        
    def deactivate_user(self, emp_id):
        user = self.users[emp_id]
        if self._last_admin(user):
            raise ValueError('Cannot deactivate last active admin')
        user.active = False
        self.employees.require_employee(emp_id).active = False
        if self.current_user is user:
            self.log_out()
