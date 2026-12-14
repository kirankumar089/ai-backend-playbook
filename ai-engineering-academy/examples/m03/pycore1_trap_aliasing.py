items = [1]; alias = items; copy = items[:]
alias.append(2)
print("original:", items, "alias:", alias, "copy:", copy)
