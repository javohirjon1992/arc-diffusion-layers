from lab import run, RUNS, os
while True:
    choice=input('1. Quick test   2. Full experiment   3. Results   0. Exit > ').strip()
    if choice=='0':break
    if choice in ('1','2'):print(run(choice=='1'))
    if choice=='3':
        RUNS.mkdir(exist_ok=True)
        os.startfile(str(RUNS))
