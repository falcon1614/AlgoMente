import random
a = random.randint(1,10)

count = 0;
while True:
    guess = int(input("Enter Number b/w 1 to 10: "))
    count+=1
    if a==guess:
        print("You Correct in Attempt",count)
        break
    elif guess > a:
        print("Little Down")
    elif guess < a:
        print("Little Increase")
