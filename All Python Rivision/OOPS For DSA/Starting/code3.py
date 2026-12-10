class Employees:
    
    company = "TCS"  # Class Variable
    Total_Employees = 0  # Class Variable
    
    
    def __init__(self,name,salary):
        self.name = name  # Instance Variable
        self.salary = salary  # Instance Variable
        Employees.Total_Employees += 1
    
    
    def display_details(self):
        print("Employee Name:",self.name)
        print("Employee Salary:",self.salary)
        print("Company:",Employees.company)
    
    
    @classmethod
    def change_company(cls,new_company):
        cls.company = new_company





emp1 = Employees("Amit",50000)
emp2 = Employees("Rohit",60000)


print("----------------")
Employees.change_company("Infosys")  # Changing Company Name using Class Method
emp1.display_details()
print("Total Employees:", Employees.Total_Employees)
print("----------------")
emp2.display_details()


