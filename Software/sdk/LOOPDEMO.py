import atlasos
i = 1
total = 0
result = 0
while i <= 5:
    total = total+i
    atlasos.putc(48+i)
    i = i+1
if total == 15:
    result = 42
else:
    result = 0
atlasos.putc(10)
exit(result)
