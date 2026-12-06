"""Iwin: read-only summaries. System enforces role permissions."""
class Dashboard:
    def __init__(self, employees, departments, attendance, leave, payroll):
        self.employees, self.departments = employees, departments
        self.attendance, self.leave, self.payroll = attendance, leave, payroll

    def show_all_employees(self):
        return self.employees.get_emp_summary()
    
    def show_departments(self):
        rows = self.departments.view_department()
        employees = self.employees.get_emp_summary()
        return [dict(**d, employees=[e['emp_id'] for e in employees if e['department']==d['name']]) for d in rows]
    
    def show_active_emp(self):
        return sum(e.active for e in self.employees.employees.values())
    
    def show_absent_emp(self, date):
        return [r for r in self.attendance.view_attendance(date=date) if r['status']=='Absent' and self.employees.employees[r['emp_id']].active]
    
    def show_pending_leave(self, emp_id=None):
        return [r for r in self.leave.get_pending_leave() if emp_id is None or r['emp_id']==emp_id]
    
    def show_attendance_summary(self, date):
        return self.attendance.get_attend_summary(date)
    
    def show_payroll_summary(self, month):
        return self.payroll.get_payroll_summary(month)
