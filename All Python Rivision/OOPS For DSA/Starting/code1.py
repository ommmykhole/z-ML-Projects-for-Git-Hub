class Student:
    college = "AESIMR"
    
    def __init__(self,name,age,course):
        self.name = name
        self.age = age
        self.course = course
        
    def display_details(self):
        print("Student Name:", self.name)
        print("Student Age:", self.age)
        print("Student Course:", self.course)
        print("College:", self.college)
        






st1 = Student("Amit", 20, "B.Tech")
st2 = Student("Rohit", 21, "M.Tech")


st1.display_details()
st2.display_details()


