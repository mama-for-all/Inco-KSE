import random

def generate_captcha():

    operators = ['+', '-', '*']
    
    while True:
        a = random.randint(1, 10)
        b = random.randint(1, 10)
        c = random.randint(1, 10)
        
        op1 = random.choice(operators)
        op2 = random.choice(operators)
        
        expr1 = f"({a} {op1} {b})"
        
        if op1 == '+': res1 = a + b
        elif op1 == '-': res1 = a - b
        elif op1 == '*': res1 = a * b
        
        full_expr = f"{expr1} {op2} {c}"
        
        if op2 == '+': res_final = res1 + c
        elif op2 == '-': res_final = res1 - c
        elif op2 == '*': res_final = res1 * c
        
        if -100 <= res_final <= 100:
            return full_expr, str(res_final)
