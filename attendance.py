class Attendance:
    def __init__(self, all_employees=None):
        self.attendance_records = {}
        self.all_employees = set(all_employees) if all_employees else set()

    def _time_to_minutes(self, time_str):
        hours, minutes = map(int, time_str.split(":"))
        return hours * 60 + minutes

    def check_in(self):
        emp_id = input("Enter Employee ID (e.g., E0001): ").strip()
        date = input("Enter Date (YYYY-MM-DD): ").strip()
        time_in = input("Enter Check-in Time (HH:MM): ").strip()

        self.all_employees.add(emp_id)

        if emp_id not in self.attendance_records:
            self.attendance_records[emp_id] = []

        if self.find_attendance(emp_id, date):
            print(f"Error: {emp_id} has already checked in on {date}.")
            return

        self.attendance_records[emp_id].append({
            "date": date,
            "check_in": time_in,
            "check_out": None
        })
        print(f"Check-in recorded for {emp_id} on {date} at {time_in}.")

    def check_out(self):
        emp_id = input("Enter Employee ID (e.g., E0001): ").strip()
        date = input("Enter Date (YYYY-MM-DD): ").strip()

        record = self.find_attendance(emp_id, date)
        if not record:
            print(f"Error: No check-in record found for {emp_id} on {date}.")
            return

        if record["check_out"] is not None:
            print(f"Error: {emp_id} has already checked out on {date} at {record['check_out']}.")
            return

        time_in = record["check_in"]
        while True:
            time_out = input("Enter Check-out Time (HH:MM): ").strip()
            if self._time_to_minutes(time_out) < self._time_to_minutes(time_in):
                print(f"Invalid time! Check-out ({time_out}) cannot be earlier than check-in ({time_in}).")
            else:
                record["check_out"] = time_out
                print(f"Check-out recorded for {emp_id} on {date} at {time_out}.")
                break

    def get_attendance(self, emp_id):
        if emp_id not in self.attendance_records:
            return []

        history = []
        for record in self.attendance_records[emp_id]:
            status = "Present" if record.get("check_in") else "Absent"
            history.append({
                "date": record["date"],
                "status": status,
                "check_in": record["check_in"],
                "check_out": record["check_out"]
            })
        return history

    def view_attendance(self):
        if not self.attendance_records:
            print("No attendance records available.")
            return

        print("\n--- Attendance Records ---")
        for emp_id, records_list in self.attendance_records.items():
            print(f"Employee ID: {emp_id}")
            for rec in records_list:
                print(
                    f"  Date: {rec['date']} | "
                    f"Check-in: {rec['check_in']} | "
                    f"Check-out: {rec['check_out']}"
                )
        print("--------------------------\n")

    def find_attendance(self, emp_id, date):
        if emp_id in self.attendance_records:
            for record in self.attendance_records[emp_id]:
                if record["date"] == date:
                    return record
        return None

    def get_attend_summary(self, date):
        present_count = 0
        absent_count = 0

        for emp_id in self.all_employees:
            record = self.find_attendance(emp_id, date)
            if record and record.get("check_in") is not None:
                present_count += 1
            else:
                absent_count += 1

        return present_count, absent_count
