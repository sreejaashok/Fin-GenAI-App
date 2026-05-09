import os

# Define the folder structure for Git
folders = ['data', 'database', 'scripts']
for folder in folders:
    os.makedirs(folder, exist_ok=True)

# Create an empty __init__.py in scripts to make it a package
with open('scripts/__init__.py', 'w') as f:
    pass

print("Structure created. Now place the code files into their respective folders.")