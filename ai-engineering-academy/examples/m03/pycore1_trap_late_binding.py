functions = [lambda: i for i in range(3)]
print("late-bound:", [fn() for fn in functions])
print("captured:", [(lambda n=i: n)() for i in range(3)])
