with open('index.html', encoding='utf-8') as f:
    for i, line in enumerate(f):
        if any(k in line for k in ['dataset.l', 'data-l', 'switch', 'vOverview', 'vNetwork', 'vDeep']):
            print(f'{i+1}: {line.strip()[:100]}')
