"""Iwin: terminal UI, authorization and wiring. Services are trusted internal code."""
from datetime import datetime
from pprint import pprint
from employee import EmployeeManager
from department import DepartmentManager
from attendance import Attendance
from leave import Leave
from payroll import Payroll
from report import Report, EMP_FIELDS, DEPT_FIELDS, HR_FIELDS
from user import UserManager
from dashboard import Dashboard
from storage import Storage
from decimal import Decimal

class Num(Decimal):
    def __repr__(self):
        return str(self)

def clean(value):
    if isinstance(value, Decimal):
        return Num(value)
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value
        

class System:
    SELF = {'profile','check_in','check_out','attendance','request_leave','my_leave','my_payroll'}
    HR = {'add_employee','employees','update_employee','department','position','assign','attendance_all',
          'leave_review','payroll','reports','dashboard','attendance_entry','pending_leave','leave_comment'}
    ADMIN = {'create_user','assign_role','deactivate_user'}

    def __init__(self, path='data/state.json', report_dir='reports', now=datetime.now):
        self.departments = DepartmentManager()
        self.employees = EmployeeManager(self.departments)
        self.leave = Leave(self.employees)
        self.attendance = Attendance(self.employees, self.leave, now)
        self.payroll = Payroll(self.employees, self.attendance)
        self.users = UserManager(self.employees)
        self.report = Report(self.employees, self.departments, self.attendance, self.leave, self.payroll, report_dir)
        self.dashboard = Dashboard(self.employees, self.departments, self.attendance, self.leave, self.payroll)
        self.storage = Storage(path)

    def check_permission(self, user, action, emp_id=None):
        if user is None or user is not self.users.current_user or not user.active:
            return False
        employee = self.employees.find_employee(user.emp_id)
        if not employee or not employee.active:
            return False
        if action in self.SELF:
            return emp_id is None or emp_id == user.emp_id
        if action in self.HR:
            return user.role in {'HRStaff','admin'}
        return action in self.ADMIN and user.role == 'admin'
    
    def authorize(self, action, emp_id=None):
        if not self.check_permission(self.users.current_user, action, emp_id):
            raise PermissionError('Permission denied')
        
    def display_login_menu(self):
        print('\n=== G4 HR MANAGEMENT SYSTEM ===\n1. Login\n0. Exit')
        return input('Choice: ').strip()
    
    def display_main_menu(self, role):
        menu = [('profile','My profile'),('check_in','Check in now'),('check_out','Check out now'),
            ('attendance','My attendance'),('request_leave','Request leave'),('my_leave','My leave requests'),('my_payroll','My saved payroll')]
        if role in {'HRStaff','admin'}:
            menu += [('employees','Employee directory'),('add_employee','Add employee'),('update_employee','Update employee'),
                ('department','Manage departments'),('position','Manage positions'),('assign','Assign department/position'),
                ('attendance_all','Attendance by date'),('attendance_entry','Record past/current attendance (HR)'),
                ('pending_leave','Pending leave requests'),('leave_review','Approve/reject leave'),('leave_comment','Add evaluation comment'),
                ('payroll','Preview/process/view monthly payroll'),('dashboard','HR dashboard'),('reports','Generate/export reports')]
        if role=='admin':
            menu += [('create_user','Create user'),('assign_role','Change user role'),('deactivate_user','Deactivate user and employee')]
        print(f'\n=== {role} MENU ===')
        for i, (_, label) in enumerate(menu,1):
            print(f'{i:2}. {label}')
        print(' 0. Logout')
        choice = input('Choice: ').strip()
        if choice=='0':
            return None
        if not choice.isdigit() or not 1 <= int(choice) <= len(menu):
            raise ValueError('Invalid menu choice')
        return menu[int(choice)-1][0]
    
    def bootstrap(self):
        if self.users.users:
            return
        print('First run: create the initial admin account (use fictional data).')
        username = input('Admin username: ')
        password = input('Admin password (8+ characters): ')
        if not username.strip() or len(password)<8:
            raise ValueError('Username required and password must be at least 8 characters')
        employee = self.employees.add_employee(input('Admin name: '), int(input('Age: ')), input('Gender: '), input('Base salary: '), input('Hire date YYYY-MM-DD (blank = today):').strip() or self.attendance.now().date().isoformat())
        self.users.create_user(employee.emp_id, username, password, 'admin')
        self.storage.save(self)
        print('Admin created:', employee.emp_id)

    def _id(self):
        return input('Employee ID: ').strip().upper()
    
    def _month(self):
        return input('Month (YYYY-MM): ').strip()
    
    def _date(self):
        return input('Date (YYYY-MM-DD): ').strip()
    
    def _manage(self, kind):
        manager = self.departments
        action = input('1. Create  2. View  3. Update  4. Deactivate: ').strip()
        if action=='1':
            return getattr(manager, f'create_{kind}')(input('Name: '), input('Description: '))
        if action=='2':
            return getattr(manager, f'view_{kind}')()
        if action=='3':
            old = input('Existing name: ')
            name = input('New name (blank to keep): ')
            desc = input('New description (blank to keep): ')
            return getattr(manager, f'update_{kind}')(old, **{k:v for k,v in [('name',name),('description',desc)] if v.strip()})
        if action=='4':
            return getattr(manager, f'deactivate_{kind}')(input('Name: '))
        raise ValueError('Invalid action')
    
    def dispatch(self, action):
        self.authorize(action)
        user = self.users.current_user
        own = user.emp_id
        now = self.attendance.now()
        e, a, l, p, u = self.employees, self.attendance, self.leave, self.payroll, self.users
        if action=='profile': return e.view_employee(own)
        if action in {'check_in','check_out'}: return getattr(a, action)(own, now.date(), now.strftime('%H:%M'))
        if action=='attendance': return a.get_attendance(own, input('Start YYYY-MM-DD: '), input('End YYYY-MM-DD: '))
        if action=='request_leave': return l.request_leave(own,input('Type (annual/sick/personal): ').lower(),input('Start YYYY-MM-DD: '),input('End YYYY-MM-DD: '),input('Reason: '))
        if action=='my_leave': return [r for r in l.get_leave_summary() if r['emp_id']==own]
        if action=='my_payroll': return p.view_salary(own,self._month())
        if action=='employees': return e.get_emp_summary()
        if action=='add_employee': return e.add_employee(input('Name: '),int(input('Age: ')),input('Gender: '),input('Base salary: '),input('Hire date YYYY-MM-DD (blank = today):').strip() or now.date().isoformat()).snapshot()
        if action=='update_employee':
            key=self._id()
            field=input('Field (name/age/gender/salary): ').strip().lower()
            value=input('New value: ')
            return e.update_employee(key, **{field:int(value) if field=='age' else value}).snapshot()
        if action in {'department','position'}: return self._manage(action)
        if action=='assign':
            key=self._id(); kind=input('Assign department (d) or position (p): ').strip().lower()
            if kind=='d': return e.assign_department(key,input('Department: '))
            if kind=='p': return e.assign_position(key,input('Position: '))
            raise ValueError('Choose d or p')
        if action=='attendance_all': return a.view_attendance(date=self._date())
        if action=='attendance_entry':
            key=self._id(); date=self._date(); direction=input('Check in (i) or out (o): ').strip(); time=input('Time HH:MM: ')
            if direction not in {'i','o'}: raise ValueError('Choose i or o')
            return (a.check_in if direction=='i' else a.check_out)(key,date,time)
        if action=='pending_leave': return l.get_pending_leave()
        if action=='leave_review': return l.evaluate_request(input('Request ID: ').strip().upper(),input('Approved/Rejected: ').strip().capitalize())
        if action=='leave_comment': return l.add_comment(input('Request ID: ').strip().upper(),input('Comment: '))
        if action=='payroll':
            choice=input('1. Preview  2. Process  3. View saved  4. Totals: ').strip(); month=self._month()
            if choice=='1': return p.calculate_salary(self._id(),month)
            if choice=='2': return p.save_payroll(self._id(),month=month)
            if choice=='3': return p.view_salary(month=month)
            if choice=='4': return p.get_payroll_summary(month)
            raise ValueError('Invalid action')
        if action=='dashboard':
            date=self._date(); month=self._month(); d=self.dashboard
            return dict(active_employees=d.show_active_emp(),departments=d.show_departments(),absent_employees=d.show_absent_emp(date),pending_leave=d.show_pending_leave(),attendance=d.show_attendance_summary(date),payroll=d.show_payroll_summary(month))
        if action=='reports':
            choice=input('1. Employees  2. Departments  3. Monthly HR: ').strip()
            if choice=='1': rows,fields,name=self.report.generate_emp_report(),EMP_FIELDS,'employees.csv'
            elif choice=='2': rows,fields,name=self.report.generate_dept_report(),DEPT_FIELDS,'departments.csv'
            elif choice=='3':
                month=self._month(); rows,fields,name=self.report.generate_hr_report(month),HR_FIELDS,f'hr_{month}.csv'
            else: raise ValueError('Invalid action')
            pprint(clean(rows))
            if input('Export CSV? (y/n): ').strip().lower()=='y': return self.report.export_report(rows,name,fields)
            return 'Report displayed'
        if action=='create_user':
            account=u.create_user(self._id(),input('Username: '),input('Password: '),input('Role (employee/HRStaff/admin): ').strip())
            return {'emp_id':account.emp_id,'username':account.username,'role':account.role}
        if action=='assign_role': return u.assign_role(self._id(),input('New role (employee/HRStaff/admin): ').strip())
        if action=='deactivate_user': return u.deactivate_user(self._id())
        raise ValueError('Unknown action')
    
    def run_system(self):
        try:
            self.storage.load(self)
            self.bootstrap()
        except (ValueError, KeyError, TypeError, OSError) as exc:
            print('Startup failed. Existing data was not overwritten:', exc)
            return
        while True:
            try:
                if not self.users.current_user:
                    choice=self.display_login_menu()
                    if choice=='0': break
                    if choice!='1': raise ValueError('Invalid choice')
                    self.users.log_in(input('Username: '),input('Password: '))
                else:
                    action=self.display_main_menu(self.users.check_role())
                    if action is None:
                        self.users.log_out(); continue
                    result=self.dispatch(action)
                    self.storage.save(self)
                    pprint(clean(result) if result is not None else 'Success')
            except (ValueError, KeyError, PermissionError) as exc:
                print('Cannot complete action:', exc)
            except OSError as exc:
                print('File operation failed. Stopping to avoid further unsaved changes:', exc)
                break
            except (EOFError, KeyboardInterrupt):
                print('\nExiting.'); break
