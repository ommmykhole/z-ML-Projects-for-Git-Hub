class Bank_Account:
    bank_name = "SBI"
    
    
    def __init__(self,acount_holder,balance):
        self.account_holder = acount_holder
        self.balance = balance
    
    
    def deposit(self,amount):
        self.balance += amount
        print("Updated Balance:",self.balance)
    
    def withdraw(self,amount):
        if amount > self.balance:
            print("Insufficient Balance")
        else:
            self.balance -= amount
            print("Updated Balance:",self.balance)
    
    
    def display_details(self):
        print("Account Holder:",self.account_holder)
        print("Balance:",self.balance)
        print("Bank Name:",Bank_Account.bank_name)





bank1 = Bank_Account("Amit",10000)
bank2 = Bank_Account("Rohit",20000)
print("----------------")

bank1.display_details()
bank1.deposit(5000)
bank1.withdraw(2000)
bank1.display_details()

print("----------------")

bank2.display_details()
bank2.deposit(10000)
bank2.withdraw(5000)
bank2.display_details()