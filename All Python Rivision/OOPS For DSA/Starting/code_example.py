class Employee:

    # Class Variable
    company = "Google"
    total_employees = 0

    # Constructor
    def __init__(self, name, age, salary):

        # Instance Variables
        self.name = name
        self.age = age
        self.salary = salary

        Employee.total_employees += 1

    # Instance Method
    def display_details(self):

        print("Employee Name:", self.name)
        print("Employee Age:", self.age)
        print("Employee Salary:", self.salary)
        print("Company:", self.company)

    # Instance Method
    def increase_salary(self, amount):

        self.salary += amount

        print("Updated Salary:", self.salary)

    # Class Method
    @classmethod
    def change_company(cls, new_company):

        cls.company = new_company

    # Static Method
    @staticmethod
    def check_age(age):

        if age >= 18:
            return "Eligible"

        else:
            return "Not Eligible"


# Creating Objects
emp1 = Employee("Om", 22, 50000)

emp2 = Employee("Rahul", 24, 60000)


# Display Employee Details
emp1.display_details()

print("----------------")

emp2.display_details()

print("----------------")


# Updating Instance Variable
emp1.increase_salary(10000)

print("----------------")


# Updating Class Variable
Employee.change_company("Microsoft")

print("Company:", Employee.company)

print("----------------")


# Static Method
print(Employee.check_age(22))

print("----------------")


# Total Employees
print("Total Employees:", Employee.total_employees)