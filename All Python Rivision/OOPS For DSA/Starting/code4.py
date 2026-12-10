class Product:
    def __init__(self,Product_name,price,quantity):
        self.Product_name = Product_name
        self.price = price
        self.quantity = quantity
    
    
    def calculate_total(self):
        total = self.price * self.quantity
        return total
    
    
    def apply_discount(self,discount_percentage):
        discount_amount = (discount_percentage / 100) * self.calculate_total()
        discounted_total = self.calculate_total() - discount_amount
        return discounted_total
    
    def display_details(self):
        print("Product Name:", self.Product_name)
        print("Price:", self.price)
        print("Quantity:", self.quantity)
        print("Total Price:", self.calculate_total())
    
    
    @staticmethod
    def validate_price(price):
        if price < 0:
            raise ValueError("Price cannot be negative")
        else:
            return True





p1 = Product("Laptop", 50000, 2)
p2 = Product("Smartphone", 20000, 3)



print("-----------------")

p1.display_details()
print("Discounted Price:", p1.apply_discount(10))

print("-----------------")
p2.display_details()
print("Discounted Price:", p2.apply_discount(10))