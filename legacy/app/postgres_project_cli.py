import re
import sys
from datetime import datetime
from getpass import getpass
from typing import Any, Iterable, Optional

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except ImportError:
    print("psycopg2 is not installed. Run: pip install psycopg2-binary")
    sys.exit(1)


DB_CONFIG = {
    "dbname": "Code_Arena",
    "user": "postgres",
    "password": "",
    "host": "localhost",
    "port": "5432",
}

RESET_TABLES_SQL = """
TRUNCATE TABLE
attend_testcase_contest,
attend_que_contest,
attend_testcase_assignment,
attend_que_assignment,
que_assign_assignment,
practice_assignment,
testcase,
hobby,
certificate,
profile,
contains,
job_information,
contest,
assignment,
question,
skill,
admin,
company,
developer
CASCADE;
"""


class DatabaseCLI:
    def __init__(self) -> None:
        self.conn = None

    # ---------------------- core ----------------------
    def connect(self) -> None:
        try:
            self.conn = psycopg2.connect(**DB_CONFIG)
            self.conn.autocommit = False
            print("Connected to PostgreSQL successfully.\n")
        except Exception as exc:
            print(f"Database connection failed: {exc}")
            sys.exit(1)

    def close(self) -> None:
        if self.conn is not None:
            self.conn.close()
            print("Database connection closed.")

    def execute_query(
        self,
        query: str,
        params: Optional[tuple[Any, ...]] = None,
        fetch: bool = False,
    ) -> list[dict[str, Any]] | bool:
        try:
            with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(query, params)
                if fetch:
                    return list(cur.fetchall())
                self.conn.commit()
                return True
        except Exception as exc:
            self.conn.rollback()
            print(f"Query failed: {exc}\n")
            return False

    @staticmethod
    def print_rows(rows: Iterable[dict[str, Any]]) -> None:
        rows = list(rows)
        if not rows:
            print("No records found.\n")
            return

        headers = list(rows[0].keys())
        widths = {header: len(header) for header in headers}

        for row in rows:
            for header in headers:
                value = "NULL" if row[header] is None else str(row[header])
                widths[header] = max(widths[header], len(value))

        line = "+" + "+".join("-" * (widths[h] + 2) for h in headers) + "+"
        print(line)
        print("| " + " | ".join(f"{h:<{widths[h]}}" for h in headers) + " |")
        print(line)
        for row in rows:
            print(
                "| "
                + " | ".join(
                    f"{('NULL' if row[h] is None else str(row[h])):<{widths[h]}}"
                    for h in headers
                )
                + " |"
            )
        print(line)
        print()

    @staticmethod
    def pause() -> None:
        input("Press Enter to continue...")
        print()

    @staticmethod
    def header(title: str) -> None:
        print("\n" + "=" * 72)
        print(title)
        print("=" * 72)

    def run(self) -> None:
        self.connect()
        try:
            while True:
                self.main_menu()
                choice = input("Enter your choice: ").strip()

                if choice == "1":
                    self.developer_menu()
                elif choice == "2":
                    self.profile_skill_menu()
                elif choice == "3":
                    self.question_menu()
                elif choice == "4":
                    self.assignment_menu()
                elif choice == "5":
                    self.contest_menu()
                elif choice == "6":
                    self.company_job_menu()
                elif choice == "7":
                    self.certificate_menu()
                elif choice == "8":
                    self.reports_menu()
                elif choice == "9":
                    self.admin_menu()
                elif choice == "10":
                    self.custom_query_menu()
                elif choice == "11":
                    print("Exiting...")
                    break
                else:
                    print("Invalid choice. Try again.\n")
        finally:
            self.close()

    def main_menu(self) -> None:
        self.header("CODE ARENA - MAIN MENU")
        print("1.  Developer Management")
        print("2.  Profile and Skill Management")
        print("3.  Question and Testcase Management")
        print("4.  Assignment Management")
        print("5.  Contest Management")
        print("6.  Company and Job Management")
        print("7.  Certificate Management")
        print("8.  Reports and Analytics")
        print("9.  Admin Tools")
        print("10. Custom SQL Query")
        print("11. Exit")
        print("-" * 72)

    # ---------------------- validation ----------------------
    @staticmethod
    def is_valid_email(email: str) -> bool:
        pattern = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
        return bool(re.fullmatch(pattern, email))

    @staticmethod
    def is_valid_phone(phone: str) -> bool:
        return phone.isdigit() and 7 <= len(phone) <= 15

    @staticmethod
    def is_valid_gender(gender: str) -> bool:
        return gender in {"M", "F", "O"}

    @staticmethod
    def is_valid_date(date_text: str) -> bool:
        try:
            datetime.strptime(date_text, "%Y-%m-%d")
            return True
        except ValueError:
            return False

    @staticmethod
    def is_valid_timestamp(date_text: str) -> bool:
        formats = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"]
        for fmt in formats:
            try:
                datetime.strptime(date_text, fmt)
                return True
            except ValueError:
                continue
        return False

    def record_exists(
        self,
        table_name: str,
        column_name: str,
        value: Any,
        exclude_column: Optional[str] = None,
        exclude_value: Optional[Any] = None,
    ) -> bool:
        query = f"SELECT 1 FROM {table_name} WHERE {column_name} = %s"
        params: list[Any] = [value]
        if exclude_column is not None and exclude_value is not None:
            query += f" AND {exclude_column} <> %s"
            params.append(exclude_value)
        query += " LIMIT 1;"
        rows = self.execute_query(query, tuple(params), fetch=True)
        return isinstance(rows, list) and len(rows) > 0

    # ---------------------- developer menu ----------------------
    def developer_menu(self) -> None:
        while True:
            self.header("DEVELOPER MANAGEMENT")
            print("1. Add Developer")
            print("2. View All Developers")
            print("3. Search Developer by ID")
            print("4. Update Developer")
            print("5. Delete Developer")
            print("6. Show Developer Full Details")
            print("7. Back")
            choice = input("Enter your choice: ").strip()

            if choice == "1":
                self.add_developer()
            elif choice == "2":
                self.view_all_developers()
            elif choice == "3":
                self.search_developer_by_id()
            elif choice == "4":
                self.update_developer()
            elif choice == "5":
                self.delete_developer()
            elif choice == "6":
                self.show_developer_full_details()
            elif choice == "7":
                break
            else:
                print("Invalid choice.\n")
            self.pause()

    def add_developer(self) -> None:
        print("\nEnter new developer details")
        dev_id = input("Developer ID: ").strip().upper()
        name = input("Name: ").strip()
        email = input("Email: ").strip().lower()
        contact = input("Contact number: ").strip()
        address = input("Address: ").strip()
        country = input("Country: ").strip().upper()
        gender = input("Gender (M/F/O): ").strip().upper()
        dob = input("Date of birth (YYYY-MM-DD): ").strip()

        if not all([dev_id, name, email, contact, country, gender, dob]):
            print("All required fields must be filled.\n")
            return
        if not self.is_valid_email(email):
            print("Invalid email format.\n")
            return
        if not self.is_valid_phone(contact):
            print("Invalid contact number.\n")
            return
        if not self.is_valid_gender(gender):
            print("Gender must be M, F, or O.\n")
            return
        if not self.is_valid_date(dob):
            print("Date must be in YYYY-MM-DD format.\n")
            return
        if self.record_exists("developer", "dev_id", dev_id):
            print("Developer ID already exists.\n")
            return
        if self.record_exists("developer", "d_email", email):
            print("Email already exists.\n")
            return

        query = """
            INSERT INTO developer
            (dev_id, d_name, d_email, d_contact_info, d_address, d_country, gender, dob)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
        """
        result = self.execute_query(
            query, (dev_id, name, email, contact, address, country, gender, dob), fetch=False
        )
        print("Developer added successfully.\n" if result is True else "Failed to add developer.\n")

    def view_all_developers(self) -> None:
        query = """
            SELECT dev_id, d_name, d_email, d_contact_info, d_country, gender, dob
            FROM developer
            ORDER BY dev_id;
        """
        rows = self.execute_query(query, fetch=True)
        if isinstance(rows, list):
            self.print_rows(rows)

    def search_developer_by_id(self) -> None:
        dev_id = input("Enter Developer ID: ").strip().upper()
        query = """
            SELECT d.dev_id, d.d_name, d.d_email, d.d_contact_info, d.d_address,
                   d.d_country, d.gender, d.dob, p.current_education,
                   p.qualification, p.total_score
            FROM developer d
            LEFT JOIN profile p ON d.dev_id = p.dev_id
            WHERE d.dev_id = %s;
        """
        rows = self.execute_query(query, (dev_id,), fetch=True)
        if isinstance(rows, list):
            self.print_rows(rows)

    def update_developer(self) -> None:
        dev_id = input("Enter Developer ID to update: ").strip().upper()
        rows = self.execute_query(
            "SELECT * FROM developer WHERE dev_id = %s;", (dev_id,), fetch=True
        )
        if not isinstance(rows, list) or not rows:
            print("Developer not found.\n")
            return

        developer = rows[0]
        print("Leave field blank to keep current value.\n")
        name = input(f"Name [{developer['d_name']}]: ").strip() or developer["d_name"]
        email = input(f"Email [{developer['d_email']}]: ").strip().lower() or developer["d_email"]
        contact = input(f"Contact [{developer['d_contact_info']}]: ").strip() or str(developer["d_contact_info"])
        address = input(f"Address [{developer['d_address']}]: ").strip() or (developer["d_address"] or "")
        country = input(f"Country [{developer['d_country']}]: ").strip().upper() or developer["d_country"]
        gender = input(f"Gender [{developer['gender']}]: ").strip().upper() or developer["gender"]
        dob = input(f"DOB [{developer['dob']}]: ").strip() or str(developer["dob"])

        if not self.is_valid_email(email):
            print("Invalid email format.\n")
            return
        if not self.is_valid_phone(contact):
            print("Invalid contact number.\n")
            return
        if not self.is_valid_gender(gender):
            print("Gender must be M, F, or O.\n")
            return
        if not self.is_valid_date(dob):
            print("Date must be in YYYY-MM-DD format.\n")
            return
        if self.record_exists("developer", "d_email", email, "dev_id", dev_id):
            print("Email already exists for another developer.\n")
            return

        query = """
            UPDATE developer
            SET d_name = %s, d_email = %s, d_contact_info = %s, d_address = %s,
                d_country = %s, gender = %s, dob = %s
            WHERE dev_id = %s;
        """
        result = self.execute_query(
            query, (name, email, contact, address, country, gender, dob, dev_id), fetch=False
        )
        print("Developer updated successfully.\n" if result is True else "Failed to update developer.\n")

    def delete_developer(self) -> None:
        dev_id = input("Enter Developer ID to delete: ").strip().upper()
        if not self.record_exists("developer", "dev_id", dev_id):
            print("Developer not found.\n")
            return
        confirm = input(f"Type DELETE to remove {dev_id}: ").strip()
        if confirm != "DELETE":
            print("Delete cancelled.\n")
            return
        result = self.execute_query("DELETE FROM developer WHERE dev_id = %s;", (dev_id,), fetch=False)
        print("Developer deleted successfully.\n" if result is True else "Failed to delete developer.\n")

    def show_developer_full_details(self) -> None:
        dev_id = input("Enter Developer ID: ").strip().upper()

        basic = self.execute_query(
            """
            SELECT d.dev_id, d.d_name, d.d_email, d.d_contact_info, d.d_address, d.d_country,
                   d.gender, d.dob, p.bio, p.current_education, p.qualification, p.total_score
            FROM developer d
            LEFT JOIN profile p ON d.dev_id = p.dev_id
            WHERE d.dev_id = %s;
            """,
            (dev_id,),
            fetch=True,
        )
        hobbies = self.execute_query(
            "SELECT h_name FROM hobby WHERE dev_id = %s ORDER BY h_name;", (dev_id,), fetch=True
        )
        skills = self.execute_query(
            """
            SELECT s.s_name, c.score
            FROM contains c
            JOIN skill s ON c.skill_id = s.skill_id
            WHERE c.dev_id = %s
            ORDER BY s.s_name;
            """,
            (dev_id,),
            fetch=True,
        )
        certificates = self.execute_query(
            """
            SELECT title, rank, con_id
            FROM certificate
            WHERE dev_id = %s
            ORDER BY rank;
            """,
            (dev_id,),
            fetch=True,
        )

        print("\nBASIC DETAILS")
        if isinstance(basic, list):
            self.print_rows(basic)
        print("HOBBIES")
        if isinstance(hobbies, list):
            self.print_rows(hobbies)
        print("SKILLS")
        if isinstance(skills, list):
            self.print_rows(skills)
        print("CERTIFICATES")
        if isinstance(certificates, list):
            self.print_rows(certificates)

    # ---------------------- profile & skill ----------------------
    def profile_skill_menu(self) -> None:
        while True:
            self.header("PROFILE AND SKILL MANAGEMENT")
            print("1. Add or Update Profile")
            print("2. Add Hobby")
            print("3. Remove Hobby")
            print("4. View Developer Hobbies")
            print("5. Add Skill")
            print("6. Assign Skill to Developer")
            print("7. Update Developer Skill Score")
            print("8. View Skills of Developer")
            print("9. View Developers by Skill")
            print("10. Back")
            choice = input("Enter your choice: ").strip()

            if choice == "1":
                self.add_or_update_profile()
            elif choice == "2":
                self.add_hobby()
            elif choice == "3":
                self.remove_hobby()
            elif choice == "4":
                self.view_hobbies()
            elif choice == "5":
                self.add_skill()
            elif choice == "6":
                self.assign_skill_to_developer()
            elif choice == "7":
                self.update_skill_score()
            elif choice == "8":
                self.view_skills_of_developer()
            elif choice == "9":
                self.view_developers_by_skill()
            elif choice == "10":
                break
            else:
                print("Invalid choice.\n")
            self.pause()

    def add_or_update_profile(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        if not self.record_exists("developer", "dev_id", dev_id):
            print("Developer does not exist.\n")
            return

        bio = input("Bio: ").strip()
        current_education = input("Current Education: ").strip().upper()
        year_of_graduation = input("Year of Graduation (YYYY-MM-DD, optional): ").strip()
        qualification = input("Qualification: ").strip().upper()
        total_score = input("Total Score [0]: ").strip() or "0"

        if year_of_graduation and not self.is_valid_date(year_of_graduation):
            print("Year of graduation must be in YYYY-MM-DD format.\n")
            return
        if not total_score.isdigit():
            print("Total score must be numeric.\n")
            return

        exists = self.record_exists("profile", "dev_id", dev_id)
        if exists:
            query = """
                UPDATE profile
                SET bio = %s,
                    current_education = %s,
                    year_of_graduation = %s,
                    qualification = %s,
                    total_score = %s
                WHERE dev_id = %s;
            """
            params = (bio or None, current_education or None, year_of_graduation or None,
                      qualification or None, int(total_score), dev_id)
            result = self.execute_query(query, params, fetch=False)
            print("Profile updated successfully.\n" if result is True else "Failed to update profile.\n")
        else:
            query = """
                INSERT INTO profile
                (dev_id, bio, avatar, current_education, year_of_graduation, qualification, total_score)
                VALUES (%s, %s, NULL, %s, %s, %s, %s);
            """
            params = (dev_id, bio or None, current_education or None, year_of_graduation or None,
                      qualification or None, int(total_score))
            result = self.execute_query(query, params, fetch=False)
            print("Profile added successfully.\n" if result is True else "Failed to add profile.\n")

    def add_hobby(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        hobby = input("Hobby name: ").strip().title()
        if not self.record_exists("developer", "dev_id", dev_id):
            print("Developer does not exist.\n")
            return
        if not hobby:
            print("Hobby name cannot be empty.\n")
            return
        if self.execute_query(
            "INSERT INTO hobby (h_name, dev_id) VALUES (%s, %s);", (hobby, dev_id), fetch=False
        ) is True:
            print("Hobby added successfully.\n")
        else:
            print("Failed to add hobby.\n")

    def remove_hobby(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        hobby = input("Hobby name to remove: ").strip().title()
        result = self.execute_query(
            "DELETE FROM hobby WHERE dev_id = %s AND h_name = %s;", (dev_id, hobby), fetch=False
        )
        print("Hobby removed successfully.\n" if result is True else "Failed to remove hobby.\n")

    def view_hobbies(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        rows = self.execute_query(
            "SELECT h_name FROM hobby WHERE dev_id = %s ORDER BY h_name;", (dev_id,), fetch=True
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def add_skill(self) -> None:
        skill_id = input("Skill ID: ").strip().upper()
        name = input("Skill name: ").strip().upper()
        description = input("Description: ").strip()
        improvement = input("Improvement notes: ").strip()

        if not skill_id or not name or not description:
            print("Skill ID, name, and description are required.\n")
            return
        if self.record_exists("skill", "skill_id", skill_id):
            print("Skill ID already exists.\n")
            return
        if self.record_exists("skill", "s_name", name):
            print("Skill name already exists.\n")
            return

        result = self.execute_query(
            """
            INSERT INTO skill (skill_id, s_name, s_description, improvement)
            VALUES (%s, %s, %s, %s);
            """,
            (skill_id, name, description, improvement or None),
            fetch=False,
        )
        print("Skill added successfully.\n" if result is True else "Failed to add skill.\n")

    def assign_skill_to_developer(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        skill_id = input("Skill ID: ").strip().upper()
        score = input("Score [0]: ").strip() or "0"

        if not self.record_exists("developer", "dev_id", dev_id):
            print("Developer does not exist.\n")
            return
        if not self.record_exists("skill", "skill_id", skill_id):
            print("Skill does not exist.\n")
            return
        if not score.isdigit():
            print("Score must be numeric.\n")
            return

        result = self.execute_query(
            "INSERT INTO contains (skill_id, dev_id, score) VALUES (%s, %s, %s);",
            (skill_id, dev_id, int(score)),
            fetch=False,
        )
        print("Skill assigned successfully.\n" if result is True else "Failed to assign skill.\n")

    def update_skill_score(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        skill_id = input("Skill ID: ").strip().upper()
        score = input("New score: ").strip()
        if not score.isdigit():
            print("Score must be numeric.\n")
            return
        result = self.execute_query(
            "UPDATE contains SET score = %s WHERE dev_id = %s AND skill_id = %s;",
            (int(score), dev_id, skill_id),
            fetch=False,
        )
        print("Skill score updated successfully.\n" if result is True else "Failed to update skill score.\n")

    def view_skills_of_developer(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        rows = self.execute_query(
            """
            SELECT s.skill_id, s.s_name, c.score
            FROM contains c
            JOIN skill s ON c.skill_id = s.skill_id
            WHERE c.dev_id = %s
            ORDER BY s.s_name;
            """,
            (dev_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def view_developers_by_skill(self) -> None:
        skill_id = input("Skill ID: ").strip().upper()
        rows = self.execute_query(
            """
            SELECT d.dev_id, d.d_name, c.score
            FROM contains c
            JOIN developer d ON c.dev_id = d.dev_id
            WHERE c.skill_id = %s
            ORDER BY c.score DESC;
            """,
            (skill_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    # ---------------------- question & testcase ----------------------
    def question_menu(self) -> None:
        while True:
            self.header("QUESTION AND TESTCASE MANAGEMENT")
            print("1. Add Question")
            print("2. View All Questions")
            print("3. Search Question by ID")
            print("4. View Questions by Skill")
            print("5. Update Question")
            print("6. Delete Question")
            print("7. Add Testcase")
            print("8. View Testcases of Question")
            print("9. Delete Testcase")
            print("10. Back")
            choice = input("Enter your choice: ").strip()

            if choice == "1":
                self.add_question()
            elif choice == "2":
                self.view_all_questions()
            elif choice == "3":
                self.search_question_by_id()
            elif choice == "4":
                self.view_questions_by_skill()
            elif choice == "5":
                self.update_question()
            elif choice == "6":
                self.delete_question()
            elif choice == "7":
                self.add_testcase()
            elif choice == "8":
                self.view_testcases_of_question()
            elif choice == "9":
                self.delete_testcase()
            elif choice == "10":
                break
            else:
                print("Invalid choice.\n")
            self.pause()

    def add_question(self) -> None:
        que_id = input("Question ID: ").strip().upper()
        title = input("Title: ").strip()
        file_path = input("File path: ").strip()
        difficulty = input("Difficulty (BEGINNER/MODERATE/EXPERT): ").strip().upper()
        total_score = input("Total score: ").strip()
        skill_id = input("Skill ID: ").strip().upper()

        if not all([que_id, title, file_path, difficulty, total_score, skill_id]):
            print("All fields are required.\n")
            return
        if difficulty not in {"BEGINNER", "MODERATE", "EXPERT"}:
            print("Invalid difficulty level.\n")
            return
        if not total_score.isdigit():
            print("Total score must be numeric.\n")
            return
        if not self.record_exists("skill", "skill_id", skill_id):
            print("Skill does not exist.\n")
            return

        result = self.execute_query(
            """
            INSERT INTO question (que_id, title, file_path, difficulty_level, total_score, skill_id)
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            (que_id, title, file_path, difficulty, int(total_score), skill_id),
            fetch=False,
        )
        print("Question added successfully.\n" if result is True else "Failed to add question.\n")

    def view_all_questions(self) -> None:
        rows = self.execute_query(
            "SELECT que_id, title, file_path, difficulty_level, total_score, skill_id FROM question ORDER BY que_id;",
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def search_question_by_id(self) -> None:
        que_id = input("Question ID: ").strip().upper()
        rows = self.execute_query(
            "SELECT * FROM question WHERE que_id = %s;", (que_id,), fetch=True
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def view_questions_by_skill(self) -> None:
        skill_id = input("Skill ID: ").strip().upper()
        rows = self.execute_query(
            "SELECT que_id, title, difficulty_level, total_score FROM question WHERE skill_id = %s ORDER BY que_id;",
            (skill_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def update_question(self) -> None:
        que_id = input("Question ID to update: ").strip().upper()
        rows = self.execute_query("SELECT * FROM question WHERE que_id = %s;", (que_id,), fetch=True)
        if not isinstance(rows, list) or not rows:
            print("Question not found.\n")
            return
        question = rows[0]
        title = input(f"Title [{question['title']}]: ").strip() or question["title"]
        file_path = input(f"File path [{question['file_path']}]: ").strip() or question["file_path"]
        difficulty = input(f"Difficulty [{question['difficulty_level']}]: ").strip().upper() or question["difficulty_level"]
        total_score = input(f"Total score [{question['total_score']}]: ").strip() or str(question["total_score"])
        skill_id = input(f"Skill ID [{question['skill_id']}]: ").strip().upper() or question["skill_id"]

        if difficulty not in {"BEGINNER", "MODERATE", "EXPERT"}:
            print("Invalid difficulty level.\n")
            return
        if not total_score.isdigit():
            print("Total score must be numeric.\n")
            return
        if not self.record_exists("skill", "skill_id", skill_id):
            print("Skill does not exist.\n")
            return

        result = self.execute_query(
            """
            UPDATE question
            SET title = %s, file_path = %s, difficulty_level = %s, total_score = %s, skill_id = %s
            WHERE que_id = %s;
            """,
            (title, file_path, difficulty, int(total_score), skill_id, que_id),
            fetch=False,
        )
        print("Question updated successfully.\n" if result is True else "Failed to update question.\n")

    def delete_question(self) -> None:
        que_id = input("Question ID to delete: ").strip().upper()
        result = self.execute_query("DELETE FROM question WHERE que_id = %s;", (que_id,), fetch=False)
        print("Question deleted successfully.\n" if result is True else "Failed to delete question.\n")

    def add_testcase(self) -> None:
        que_id = input("Question ID: ").strip().upper()
        test_input = input("Input: ").strip()
        output = input("Output: ").strip()

        if not self.record_exists("question", "que_id", que_id):
            print("Question does not exist.\n")
            return
        if not output:
            print("Output is required.\n")
            return

        result = self.execute_query(
            "INSERT INTO testcase (input, que_id, output) VALUES (%s, %s, %s);",
            (test_input, que_id, output),
            fetch=False,
        )
        print("Testcase added successfully.\n" if result is True else "Failed to add testcase.\n")

    def view_testcases_of_question(self) -> None:
        que_id = input("Question ID: ").strip().upper()
        rows = self.execute_query(
            "SELECT input, output FROM testcase WHERE que_id = %s ORDER BY input;",
            (que_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def delete_testcase(self) -> None:
        que_id = input("Question ID: ").strip().upper()
        test_input = input("Input of testcase to delete: ").strip()
        result = self.execute_query(
            "DELETE FROM testcase WHERE que_id = %s AND input = %s;",
            (que_id, test_input),
            fetch=False,
        )
        print("Testcase deleted successfully.\n" if result is True else "Failed to delete testcase.\n")

    # ---------------------- assignment ----------------------
    def assignment_menu(self) -> None:
        while True:
            self.header("ASSIGNMENT MANAGEMENT")
            print("1. Create Assignment")
            print("2. View All Assignments")
            print("3. Search Assignment by ID")
            print("4. Assign Question to Assignment")
            print("5. View Questions in Assignment")
            print("6. Register Developer in Practice Assignment")
            print("7. View Developers in Assignment")
            print("8. Record Assignment Question Attempt")
            print("9. Record Assignment Testcase Result")
            print("10. View Assignment Progress of Developer")
            print("11. Back")
            choice = input("Enter your choice: ").strip()

            if choice == "1":
                self.create_assignment()
            elif choice == "2":
                self.view_all_assignments()
            elif choice == "3":
                self.search_assignment_by_id()
            elif choice == "4":
                self.assign_question_to_assignment()
            elif choice == "5":
                self.view_questions_in_assignment()
            elif choice == "6":
                self.register_developer_in_assignment()
            elif choice == "7":
                self.view_developers_in_assignment()
            elif choice == "8":
                self.record_assignment_question_attempt()
            elif choice == "9":
                self.record_assignment_testcase_result()
            elif choice == "10":
                self.view_assignment_progress_of_developer()
            elif choice == "11":
                break
            else:
                print("Invalid choice.\n")
            self.pause()

    def create_assignment(self) -> None:
        assi_id = input("Assignment ID: ").strip().upper()
        name = input("Assignment name: ").strip()
        description = input("Description: ").strip()
        status = input("Status (PUBLISH/UN-PUBLISH): ").strip().upper()
        skill_id = input("Skill ID: ").strip().upper()
        adm_id = input("Admin ID: ").strip().upper()

        if status not in {"PUBLISH", "UN-PUBLISH"}:
            print("Invalid assignment status.\n")
            return
        if not self.record_exists("skill", "skill_id", skill_id):
            print("Skill does not exist.\n")
            return
        if not self.record_exists("admin", "adm_id", adm_id):
            print("Admin does not exist.\n")
            return

        result = self.execute_query(
            """
            INSERT INTO assignment (assi_id, a_name, a_description, a_status, skill_id, adm_id)
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            (assi_id, name, description, status, skill_id, adm_id),
            fetch=False,
        )
        print("Assignment created successfully.\n" if result is True else "Failed to create assignment.\n")

    def view_all_assignments(self) -> None:
        rows = self.execute_query(
            "SELECT assi_id, a_name, a_description, a_status, skill_id, adm_id FROM assignment ORDER BY assi_id;",
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def search_assignment_by_id(self) -> None:
        assi_id = input("Assignment ID: ").strip().upper()
        rows = self.execute_query(
            "SELECT * FROM assignment WHERE assi_id = %s;", (assi_id,), fetch=True
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def assign_question_to_assignment(self) -> None:
        assi_id = input("Assignment ID: ").strip().upper()
        que_id = input("Question ID: ").strip().upper()

        if not self.record_exists("assignment", "assi_id", assi_id):
            print("Assignment does not exist.\n")
            return
        if not self.record_exists("question", "que_id", que_id):
            print("Question does not exist.\n")
            return

        result = self.execute_query(
            "INSERT INTO que_assign_assignment (que_id, assi_id) VALUES (%s, %s);",
            (que_id, assi_id),
            fetch=False,
        )
        print("Question assigned successfully.\n" if result is True else "Failed to assign question.\n")

    def view_questions_in_assignment(self) -> None:
        assi_id = input("Assignment ID: ").strip().upper()
        rows = self.execute_query(
            """
            SELECT q.que_id, q.title, q.difficulty_level, q.total_score
            FROM que_assign_assignment qa
            JOIN question q ON qa.que_id = q.que_id
            WHERE qa.assi_id = %s
            ORDER BY q.que_id;
            """,
            (assi_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def register_developer_in_assignment(self) -> None:
        assi_id = input("Assignment ID: ").strip().upper()
        dev_id = input("Developer ID: ").strip().upper()
        result = self.execute_query(
            "INSERT INTO practice_assignment (assi_id, dev_id) VALUES (%s, %s);",
            (assi_id, dev_id),
            fetch=False,
        )
        print("Developer registered successfully.\n" if result is True else "Failed to register developer.\n")

    def view_developers_in_assignment(self) -> None:
        assi_id = input("Assignment ID: ").strip().upper()
        rows = self.execute_query(
            """
            SELECT d.dev_id, d.d_name
            FROM practice_assignment pa
            JOIN developer d ON pa.dev_id = d.dev_id
            WHERE pa.assi_id = %s
            ORDER BY d.dev_id;
            """,
            (assi_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def record_assignment_question_attempt(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        que_id = input("Question ID: ").strip().upper()
        assi_id = input("Assignment ID: ").strip().upper()
        status = input("Status (SOLVED/UNSOLVED): ").strip().upper()
        if status not in {"SOLVED", "UNSOLVED"}:
            print("Invalid status.\n")
            return
        result = self.execute_query(
            """
            INSERT INTO attend_que_assignment (dev_id, que_id, assi_id, status)
            VALUES (%s, %s, %s, %s);
            """,
            (dev_id, que_id, assi_id, status),
            fetch=False,
        )
        print("Attempt recorded successfully.\n" if result is True else "Failed to record attempt.\n")

    def record_assignment_testcase_result(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        que_id = input("Question ID: ").strip().upper()
        assi_id = input("Assignment ID: ").strip().upper()
        test_input = input("Testcase input: ").strip()
        status = input("Status (PASS/FAIL): ").strip().upper()
        if status not in {"PASS", "FAIL"}:
            print("Invalid status.\n")
            return
        result = self.execute_query(
            """
            INSERT INTO attend_testcase_assignment (dev_id, que_id, assi_id, input, status)
            VALUES (%s, %s, %s, %s, %s);
            """,
            (dev_id, que_id, assi_id, test_input, status),
            fetch=False,
        )
        print("Testcase result recorded successfully.\n" if result is True else "Failed to record testcase result.\n")

    def view_assignment_progress_of_developer(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        rows = self.execute_query(
            """
            SELECT assi_id,
                   COUNT(*) AS total_questions,
                   SUM(CASE WHEN status = 'SOLVED' THEN 1 ELSE 0 END) AS solved,
                   SUM(CASE WHEN status = 'UNSOLVED' THEN 1 ELSE 0 END) AS unsolved
            FROM attend_que_assignment
            WHERE dev_id = %s
            GROUP BY assi_id
            ORDER BY assi_id;
            """,
            (dev_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    # ---------------------- contest ----------------------
    def contest_menu(self) -> None:
        while True:
            self.header("CONTEST MANAGEMENT")
            print("1. Create Contest")
            print("2. View All Contests")
            print("3. Search Contest by ID")
            print("4. Record Contest Question Attempt")
            print("5. Record Contest Testcase Result")
            print("6. View Contest Participants")
            print("7. View Contest Leaderboard")
            print("8. Back")
            choice = input("Enter your choice: ").strip()

            if choice == "1":
                self.create_contest()
            elif choice == "2":
                self.view_all_contests()
            elif choice == "3":
                self.search_contest_by_id()
            elif choice == "4":
                self.record_contest_question_attempt()
            elif choice == "5":
                self.record_contest_testcase_result()
            elif choice == "6":
                self.view_contest_participants()
            elif choice == "7":
                self.view_contest_leaderboard()
            elif choice == "8":
                break
            else:
                print("Invalid choice.\n")
            self.pause()

    def create_contest(self) -> None:
        con_id = input("Contest ID: ").strip().upper()
        name = input("Contest name: ").strip()
        start = input("Start time (YYYY-MM-DD HH:MM:SS): ").strip()
        end = input("End time (YYYY-MM-DD HH:MM:SS): ").strip()
        status = input("Status (PUBLISH/UN-PUBLISH): ").strip().upper()
        organizer_type = input("Organizer type (ADMIN/COMPANY): ").strip().upper()

        if not self.is_valid_timestamp(start) or not self.is_valid_timestamp(end):
            print("Start and end time must be valid timestamps.\n")
            return
        if status not in {"PUBLISH", "UN-PUBLISH"}:
            print("Invalid contest status.\n")
            return

        adm_id = None
        com_id = None
        if organizer_type == "ADMIN":
            adm_id = input("Admin ID: ").strip().upper()
            if not self.record_exists("admin", "adm_id", adm_id):
                print("Admin does not exist.\n")
                return
        elif organizer_type == "COMPANY":
            com_id = input("Company ID: ").strip().upper()
            if not self.record_exists("company", "com_id", com_id):
                print("Company does not exist.\n")
                return
        else:
            print("Organizer type must be ADMIN or COMPANY.\n")
            return

        result = self.execute_query(
            """
            INSERT INTO contest
            (con_id, c_name, start_time_date, end_time_date, c_status, adm_id, com_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s);
            """,
            (con_id, name, start, end, status, adm_id, com_id),
            fetch=False,
        )
        print("Contest created successfully.\n" if result is True else "Failed to create contest.\n")

    def view_all_contests(self) -> None:
        rows = self.execute_query(
            "SELECT con_id, c_name, start_time_date, end_time_date, c_status, adm_id, com_id FROM contest ORDER BY con_id;",
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def search_contest_by_id(self) -> None:
        con_id = input("Contest ID: ").strip().upper()
        rows = self.execute_query("SELECT * FROM contest WHERE con_id = %s;", (con_id,), fetch=True)
        if isinstance(rows, list):
            self.print_rows(rows)

    def record_contest_question_attempt(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        que_id = input("Question ID: ").strip().upper()
        con_id = input("Contest ID: ").strip().upper()
        status = input("Status (COMPLETE/INCOMPLETE): ").strip().upper()
        if status not in {"COMPLETE", "INCOMPLETE"}:
            print("Invalid status.\n")
            return
        result = self.execute_query(
            """
            INSERT INTO attend_que_contest (dev_id, que_id, con_id, status)
            VALUES (%s, %s, %s, %s);
            """,
            (dev_id, que_id, con_id, status),
            fetch=False,
        )
        print("Contest question attempt recorded.\n" if result is True else "Failed to record contest attempt.\n")

    def record_contest_testcase_result(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        que_id = input("Question ID: ").strip().upper()
        con_id = input("Contest ID: ").strip().upper()
        test_input = input("Testcase input: ").strip()
        status = input("Status (PASS/FAIL): ").strip().upper()
        if status not in {"PASS", "FAIL"}:
            print("Invalid status.\n")
            return
        result = self.execute_query(
            """
            INSERT INTO attend_testcase_contest (dev_id, que_id, con_id, input, status)
            VALUES (%s, %s, %s, %s, %s);
            """,
            (dev_id, que_id, con_id, test_input, status),
            fetch=False,
        )
        print("Contest testcase result recorded.\n" if result is True else "Failed to record testcase result.\n")

    def view_contest_participants(self) -> None:
        con_id = input("Contest ID: ").strip().upper()
        rows = self.execute_query(
            """
            SELECT DISTINCT d.dev_id, d.d_name
            FROM attend_que_contest aqc
            JOIN developer d ON aqc.dev_id = d.dev_id
            WHERE aqc.con_id = %s
            ORDER BY d.dev_id;
            """,
            (con_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def view_contest_leaderboard(self) -> None:
        con_id = input("Contest ID: ").strip().upper()
        rows = self.execute_query(
            """
            SELECT d.dev_id, d.d_name,
                   COUNT(*) AS attempted_questions,
                   SUM(CASE WHEN aqc.status = 'COMPLETE' THEN 1 ELSE 0 END) AS completed_questions,
                   SUM(CASE WHEN atc.status = 'PASS' THEN 1 ELSE 0 END) AS passed_testcases
            FROM attend_que_contest aqc
            JOIN developer d ON aqc.dev_id = d.dev_id
            LEFT JOIN attend_testcase_contest atc
                ON aqc.dev_id = atc.dev_id AND aqc.que_id = atc.que_id AND aqc.con_id = atc.con_id
            WHERE aqc.con_id = %s
            GROUP BY d.dev_id, d.d_name
            ORDER BY completed_questions DESC, passed_testcases DESC, d.dev_id;
            """,
            (con_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    # ---------------------- company & job ----------------------
    def company_job_menu(self) -> None:
        while True:
            self.header("COMPANY AND JOB MANAGEMENT")
            print("1. Add Company")
            print("2. View All Companies")
            print("3. Search Company by ID")
            print("4. Update Company")
            print("5. Delete Company")
            print("6. Add Job Information for Contest")
            print("7. View Job Information")
            print("8. View Contests by Company")
            print("9. Back")
            choice = input("Enter your choice: ").strip()

            if choice == "1":
                self.add_company()
            elif choice == "2":
                self.view_all_companies()
            elif choice == "3":
                self.search_company_by_id()
            elif choice == "4":
                self.update_company()
            elif choice == "5":
                self.delete_company()
            elif choice == "6":
                self.add_job_information()
            elif choice == "7":
                self.view_job_information()
            elif choice == "8":
                self.view_contests_by_company()
            elif choice == "9":
                break
            else:
                print("Invalid choice.\n")
            self.pause()

    def add_company(self) -> None:
        com_id = input("Company ID: ").strip().upper()
        name = input("Company name: ").strip()
        email = input("Company email: ").strip().lower()
        contact = input("Contact number: ").strip()
        address = input("Address: ").strip()
        country = input("Country: ").strip().upper()
        company_type = input("Company type (IT/NON-IT): ").strip().upper()
        company_size = input("Company size (GRADE A/GRADE B/GRADE C): ").strip().upper()

        if company_type not in {"IT", "NON-IT"}:
            print("Company type must be IT or NON-IT.\n")
            return
        if company_size not in {"GRADE A", "GRADE B", "GRADE C"}:
            print("Company size must be GRADE A, GRADE B, or GRADE C.\n")
            return
        if not self.is_valid_email(email):
            print("Invalid email format.\n")
            return
        if not self.is_valid_phone(contact):
            print("Invalid contact number.\n")
            return

        result = self.execute_query(
            """
            INSERT INTO company
            (com_id, c_name, c_email, c_contact_info, c_address, c_country, company_type, company_size)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
            """,
            (com_id, name, email, contact, address, country, company_type, company_size),
            fetch=False,
        )
        print("Company added successfully.\n" if result is True else "Failed to add company.\n")

    def view_all_companies(self) -> None:
        rows = self.execute_query(
            "SELECT com_id, c_name, c_email, c_country, company_type, company_size FROM company ORDER BY com_id;",
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def search_company_by_id(self) -> None:
        com_id = input("Company ID: ").strip().upper()
        rows = self.execute_query("SELECT * FROM company WHERE com_id = %s;", (com_id,), fetch=True)
        if isinstance(rows, list):
            self.print_rows(rows)

    def update_company(self) -> None:
        com_id = input("Company ID to update: ").strip().upper()
        rows = self.execute_query("SELECT * FROM company WHERE com_id = %s;", (com_id,), fetch=True)
        if not isinstance(rows, list) or not rows:
            print("Company not found.\n")
            return
        company = rows[0]

        name = input(f"Name [{company['c_name']}]: ").strip() or company["c_name"]
        email = input(f"Email [{company['c_email']}]: ").strip().lower() or company["c_email"]
        contact = input(f"Contact [{company['c_contact_info']}]: ").strip() or str(company["c_contact_info"])
        address = input(f"Address [{company['c_address']}]: ").strip() or (company["c_address"] or "")
        country = input(f"Country [{company['c_country']}]: ").strip().upper() or company["c_country"]
        company_type = input(f"Type [{company['company_type']}]: ").strip().upper() or company["company_type"]
        company_size = input(f"Size [{company['company_size']}]: ").strip().upper() or company["company_size"]

        if company_type not in {"IT", "NON-IT"}:
            print("Invalid company type.\n")
            return
        if company_size not in {"GRADE A", "GRADE B", "GRADE C"}:
            print("Invalid company size.\n")
            return
        if not self.is_valid_email(email):
            print("Invalid email format.\n")
            return
        if not self.is_valid_phone(contact):
            print("Invalid contact number.\n")
            return

        result = self.execute_query(
            """
            UPDATE company
            SET c_name = %s, c_email = %s, c_contact_info = %s, c_address = %s,
                c_country = %s, company_type = %s, company_size = %s
            WHERE com_id = %s;
            """,
            (name, email, contact, address, country, company_type, company_size, com_id),
            fetch=False,
        )
        print("Company updated successfully.\n" if result is True else "Failed to update company.\n")

    def delete_company(self) -> None:
        com_id = input("Company ID to delete: ").strip().upper()
        result = self.execute_query("DELETE FROM company WHERE com_id = %s;", (com_id,), fetch=False)
        print("Company deleted successfully.\n" if result is True else "Failed to delete company.\n")

    def add_job_information(self) -> None:
        con_id = input("Contest ID: ").strip().upper()
        salary = input("Salary: ").strip()
        job_title = input("Job title: ").strip()
        about = input("About: ").strip()
        eligibility = input("Eligibility: ").strip()
        total_intake = input("Total intake: ").strip()

        if not salary.isdigit() or not total_intake.isdigit():
            print("Salary and intake must be numeric.\n")
            return
        if not self.record_exists("contest", "con_id", con_id):
            print("Contest does not exist.\n")
            return

        result = self.execute_query(
            """
            INSERT INTO job_information (salary, job_title, about, eligibility, total_intake, con_id)
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            (int(salary), job_title, about, eligibility, int(total_intake), con_id),
            fetch=False,
        )
        print("Job information added successfully.\n" if result is True else "Failed to add job information.\n")

    def view_job_information(self) -> None:
        rows = self.execute_query(
            "SELECT con_id, job_title, salary, eligibility, total_intake FROM job_information ORDER BY salary DESC;",
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def view_contests_by_company(self) -> None:
        com_id = input("Company ID: ").strip().upper()
        rows = self.execute_query(
            "SELECT con_id, c_name, start_time_date, end_time_date, c_status FROM contest WHERE com_id = %s ORDER BY con_id;",
            (com_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    # ---------------------- certificate ----------------------
    def certificate_menu(self) -> None:
        while True:
            self.header("CERTIFICATE MANAGEMENT")
            print("1. Issue Certificate")
            print("2. View Certificates of Developer")
            print("3. View Winners of Contest")
            print("4. Delete Certificate")
            print("5. Back")
            choice = input("Enter your choice: ").strip()

            if choice == "1":
                self.issue_certificate()
            elif choice == "2":
                self.view_certificates_of_developer()
            elif choice == "3":
                self.view_winners_of_contest()
            elif choice == "4":
                self.delete_certificate()
            elif choice == "5":
                break
            else:
                print("Invalid choice.\n")
            self.pause()

    def issue_certificate(self) -> None:
        title = input("Certificate title: ").strip()
        rank = input("Rank: ").strip()
        dev_id = input("Developer ID: ").strip().upper()
        con_id = input("Contest ID: ").strip().upper()
        if not rank.isdigit():
            print("Rank must be numeric.\n")
            return
        result = self.execute_query(
            "INSERT INTO certificate (title, rank, dev_id, con_id) VALUES (%s, %s, %s, %s);",
            (title, int(rank), dev_id, con_id),
            fetch=False,
        )
        print("Certificate issued successfully.\n" if result is True else "Failed to issue certificate.\n")

    def view_certificates_of_developer(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        rows = self.execute_query(
            "SELECT title, rank, con_id FROM certificate WHERE dev_id = %s ORDER BY rank;",
            (dev_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def view_winners_of_contest(self) -> None:
        con_id = input("Contest ID: ").strip().upper()
        rows = self.execute_query(
            """
            SELECT c.rank, d.dev_id, d.d_name, c.title
            FROM certificate c
            JOIN developer d ON c.dev_id = d.dev_id
            WHERE c.con_id = %s
            ORDER BY c.rank;
            """,
            (con_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def delete_certificate(self) -> None:
        dev_id = input("Developer ID: ").strip().upper()
        con_id = input("Contest ID: ").strip().upper()
        result = self.execute_query(
            "DELETE FROM certificate WHERE dev_id = %s AND con_id = %s;",
            (dev_id, con_id),
            fetch=False,
        )
        print("Certificate deleted successfully.\n" if result is True else "Failed to delete certificate.\n")

    # ---------------------- reports ----------------------
    def reports_menu(self) -> None:
        while True:
            self.header("REPORTS AND ANALYTICS")
            print("1. Top 5 Developers by Score")
            print("2. Developers with Certificates")
            print("3. Developers by Skill")
            print("4. Most Popular Skill")
            print("5. Highest Salary Offered")
            print("6. Developers Without Any Assignment")
            print("7. Developers Without Any Contest")
            print("8. Assignment with Maximum Questions")
            print("9. Question with Maximum Testcases")
            print("10. Contest-wise Leaderboard")
            print("11. Back")
            choice = input("Enter your choice: ").strip()

            if choice == "1":
                self.report_top_developers()
            elif choice == "2":
                self.report_developers_with_certificates()
            elif choice == "3":
                self.report_developers_by_skill()
            elif choice == "4":
                self.report_most_popular_skill()
            elif choice == "5":
                self.report_highest_salary()
            elif choice == "6":
                self.report_developers_without_assignment()
            elif choice == "7":
                self.report_developers_without_contest()
            elif choice == "8":
                self.report_assignment_with_max_questions()
            elif choice == "9":
                self.report_question_with_max_testcases()
            elif choice == "10":
                self.view_contest_leaderboard()
            elif choice == "11":
                break
            else:
                print("Invalid choice.\n")
            self.pause()

    def report_top_developers(self) -> None:
        rows = self.execute_query(
            """
            SELECT d.dev_id, d.d_name, p.total_score
            FROM developer d
            JOIN profile p ON d.dev_id = p.dev_id
            ORDER BY p.total_score DESC, d.dev_id
            LIMIT 5;
            """,
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def report_developers_with_certificates(self) -> None:
        rows = self.execute_query(
            """
            SELECT d.dev_id, d.d_name, c.title, c.rank, c.con_id
            FROM developer d
            JOIN certificate c ON d.dev_id = c.dev_id
            ORDER BY c.rank, d.dev_id;
            """,
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def report_developers_by_skill(self) -> None:
        self.view_developers_by_skill()

    def report_most_popular_skill(self) -> None:
        rows = self.execute_query(
            """
            SELECT s.skill_id, s.s_name, COUNT(*) AS developer_count
            FROM contains c
            JOIN skill s ON c.skill_id = s.skill_id
            GROUP BY s.skill_id, s.s_name
            ORDER BY developer_count DESC, s.skill_id
            LIMIT 1;
            """,
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def report_highest_salary(self) -> None:
        rows = self.execute_query(
            """
            SELECT j.con_id, c.c_name AS contest_name, j.job_title, j.salary
            FROM job_information j
            JOIN contest c ON j.con_id = c.con_id
            ORDER BY j.salary DESC
            LIMIT 1;
            """,
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def report_developers_without_assignment(self) -> None:
        rows = self.execute_query(
            """
            SELECT d.dev_id, d.d_name
            FROM developer d
            LEFT JOIN practice_assignment pa ON d.dev_id = pa.dev_id
            WHERE pa.dev_id IS NULL
            ORDER BY d.dev_id;
            """,
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def report_developers_without_contest(self) -> None:
        rows = self.execute_query(
            """
            SELECT d.dev_id, d.d_name
            FROM developer d
            LEFT JOIN attend_que_contest aqc ON d.dev_id = aqc.dev_id
            WHERE aqc.dev_id IS NULL
            ORDER BY d.dev_id;
            """,
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def report_assignment_with_max_questions(self) -> None:
        rows = self.execute_query(
            """
            SELECT a.assi_id, a.a_name, COUNT(*) AS question_count
            FROM que_assign_assignment qa
            JOIN assignment a ON qa.assi_id = a.assi_id
            GROUP BY a.assi_id, a.a_name
            ORDER BY question_count DESC, a.assi_id
            LIMIT 1;
            """,
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def report_question_with_max_testcases(self) -> None:
        rows = self.execute_query(
            """
            SELECT q.que_id, q.title, COUNT(*) AS testcase_count
            FROM testcase t
            JOIN question q ON t.que_id = q.que_id
            GROUP BY q.que_id, q.title
            ORDER BY testcase_count DESC, q.que_id
            LIMIT 1;
            """,
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    # ---------------------- admin ----------------------
    def admin_menu(self) -> None:
        while True:
            self.header("ADMIN TOOLS")
            print("1. Add Admin")
            print("2. View All Admins")
            print("3. Search Admin by ID")
            print("4. Update Admin")
            print("5. Delete Admin")
            print("6. View Assignments Created by Admin")
            print("7. View Contests Managed by Admin")
            print("8. Reset Database")
            print("9. Back")
            choice = input("Enter your choice: ").strip()

            if choice == "1":
                self.add_admin()
            elif choice == "2":
                self.view_all_admins()
            elif choice == "3":
                self.search_admin_by_id()
            elif choice == "4":
                self.update_admin()
            elif choice == "5":
                self.delete_admin()
            elif choice == "6":
                self.view_assignments_by_admin()
            elif choice == "7":
                self.view_contests_by_admin()
            elif choice == "8":
                self.reset_database()
            elif choice == "9":
                break
            else:
                print("Invalid choice.\n")
            self.pause()

    def add_admin(self) -> None:
        adm_id = input("Admin ID: ").strip().upper()
        name = input("Name: ").strip()
        gender = input("Gender (M/F/O): ").strip().upper()
        email = input("Email: ").strip().lower()
        contact = input("Contact number: ").strip()

        if not all([adm_id, name, gender, email, contact]):
            print("All fields are required.\n")
            return
        if not self.is_valid_gender(gender):
            print("Invalid gender.\n")
            return
        if not self.is_valid_email(email):
            print("Invalid email.\n")
            return
        if not self.is_valid_phone(contact):
            print("Invalid contact number.\n")
            return

        result = self.execute_query(
            "INSERT INTO admin (adm_id, a_name, gender, a_email, a_contact_info) VALUES (%s, %s, %s, %s, %s);",
            (adm_id, name, gender, email, contact),
            fetch=False,
        )
        print("Admin added successfully.\n" if result is True else "Failed to add admin.\n")

    def view_all_admins(self) -> None:
        rows = self.execute_query(
            "SELECT adm_id, a_name, gender, a_email, a_contact_info FROM admin ORDER BY adm_id;",
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def search_admin_by_id(self) -> None:
        adm_id = input("Admin ID: ").strip().upper()
        rows = self.execute_query("SELECT * FROM admin WHERE adm_id = %s;", (adm_id,), fetch=True)
        if isinstance(rows, list):
            self.print_rows(rows)

    def update_admin(self) -> None:
        adm_id = input("Admin ID to update: ").strip().upper()
        rows = self.execute_query("SELECT * FROM admin WHERE adm_id = %s;", (adm_id,), fetch=True)
        if not isinstance(rows, list) or not rows:
            print("Admin not found.\n")
            return
        admin = rows[0]

        name = input(f"Name [{admin['a_name']}]: ").strip() or admin["a_name"]
        gender = input(f"Gender [{admin['gender']}]: ").strip().upper() or admin["gender"]
        email = input(f"Email [{admin['a_email']}]: ").strip().lower() or admin["a_email"]
        contact = input(f"Contact [{admin['a_contact_info']}]: ").strip() or str(admin["a_contact_info"])

        if not self.is_valid_gender(gender):
            print("Invalid gender.\n")
            return
        if not self.is_valid_email(email):
            print("Invalid email.\n")
            return
        if not self.is_valid_phone(contact):
            print("Invalid contact number.\n")
            return

        result = self.execute_query(
            "UPDATE admin SET a_name = %s, gender = %s, a_email = %s, a_contact_info = %s WHERE adm_id = %s;",
            (name, gender, email, contact, adm_id),
            fetch=False,
        )
        print("Admin updated successfully.\n" if result is True else "Failed to update admin.\n")

    def delete_admin(self) -> None:
        adm_id = input("Admin ID to delete: ").strip().upper()
        result = self.execute_query("DELETE FROM admin WHERE adm_id = %s;", (adm_id,), fetch=False)
        print("Admin deleted successfully.\n" if result is True else "Failed to delete admin.\n")

    def view_assignments_by_admin(self) -> None:
        adm_id = input("Admin ID: ").strip().upper()
        rows = self.execute_query(
            "SELECT assi_id, a_name, a_status FROM assignment WHERE adm_id = %s ORDER BY assi_id;",
            (adm_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def view_contests_by_admin(self) -> None:
        adm_id = input("Admin ID: ").strip().upper()
        rows = self.execute_query(
            "SELECT con_id, c_name, c_status FROM contest WHERE adm_id = %s ORDER BY con_id;",
            (adm_id,),
            fetch=True,
        )
        if isinstance(rows, list):
            self.print_rows(rows)

    def reset_database(self) -> None:
        print("\nWARNING: This will delete all data from all project tables.")
        confirm = input("Type RESET to continue: ").strip()
        if confirm != "RESET":
            print("Reset cancelled.\n")
            return
        result = self.execute_query(RESET_TABLES_SQL, fetch=False)
        print("Database reset successfully.\n" if result is True else "Failed to reset database.\n")

    # ---------------------- custom query ----------------------
    def custom_query_menu(self) -> None:
        self.header("CUSTOM SQL QUERY")
        print("Only SELECT queries are allowed for safety.")
        query = input("Enter your SELECT query: ").strip()
        if not query.lower().lstrip().startswith("select"):
            print("Only SELECT queries are allowed.\n")
            return
        rows = self.execute_query(query, fetch=True)
        if isinstance(rows, list):
            self.print_rows(rows)
        self.pause()


def ask_connection_details() -> None:
    print("Enter PostgreSQL connection details.")
    use_defaults = input("Use default values from file? (y/n): ").strip().lower()

    if use_defaults == "y":
        if not DB_CONFIG["password"]:
            DB_CONFIG["password"] = getpass("Password: ")
        return

    dbname = input("Database name: ").strip()
    user = input("User: ").strip()
    password = getpass("Password: ")
    host = input("Host [localhost]: ").strip() or "localhost"
    port = input("Port [5432]: ").strip() or "5432"

    if dbname:
        DB_CONFIG["dbname"] = dbname
    if user:
        DB_CONFIG["user"] = user
    DB_CONFIG["password"] = password
    DB_CONFIG["host"] = host
    DB_CONFIG["port"] = port


if __name__ == "__main__":
    ask_connection_details()
    app = DatabaseCLI()
    app.run()
