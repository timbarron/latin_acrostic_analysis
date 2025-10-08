import os

"""
create dictionary mapping each stem to list of tuples, each tuple describing a use of the stem

eg.
"am" --> [('V11', 2), ('N11', 2), ('V81', 2), ('V11', 1), ('N11', 1), ('V81', 1)]
"""

folder = "whitakers-words-master"
dictline_path = os.path.join(folder, "DICTLINE.GEN")

# read in dictline file
first_data = []
with open(dictline_path, encoding="latin-1") as f: 
    for line in f:
        stem = line[0:75].strip()  # stem
        pos = line[76:100].strip() # part of speech
        meaning = line[110:].strip()  # meaning
        first_data.append((stem, pos, meaning))

# convert the first and second entries of each tuple to a list
data = []
for s in first_data:
    first = s[0].split()
    second = s[1].split()
    second = [''.join(second[:3])] + second[3:]
    data.append((first, second, s[2]))

# create a dictionary
stem_dict = {}
for tup in data:
    n = 1
    for stem in tup[0]:
        stem = stem.lower()
        if stem == 'zzz':
            pass
        elif stem in stem_dict:
            stem_dict[stem].append((tup[1][0], n))
        else:
            stem_dict[stem] = [(tup[1][0], n)]
        n += 1

# remove duplicates
for key, values in stem_dict.items():
    stem_dict[key] = list(set(values))



"""
create dictionary mapping each tuple of information to list of possible endings for the stem

eg.
('V31', 2) --> ['', 'ito', 'i', 'ier', 'untor', 'imini', 'unto', 'itor', 'imur', 'ite', 'itote', 'ere']
"""

folder = "whitakers-words-master"
dictline_path = os.path.join(folder, "INFLECTS.LAT")

# read in inflects file
endings = []
with open(dictline_path, encoding="latin-1") as f:  
    for line in f:
        if line[0] in ['N', 'A', 'V', 'S', 'P', '--N']:
            clean_line = line.split("--", 1)[0].strip()
            parts = clean_line.split()
            endings.append([''.join(parts[:3])] + parts[3:])

inflects_dict = {}

for lst in endings[9:]:
    if lst[-3] == '0':
        inflects_dict[(lst[0], int(lst[-4]))] = ['']
        continue
    if (lst[0], int(lst[-5])) not in inflects_dict:
        inflects_dict[(lst[0], int(lst[-5]))] = []
    inflects_dict[(lst[0], int(lst[-5]))].append(lst[-3])

# nouns
tags = ['N10', 'N20', 'N30', 'N40']

for tag in tags:
    endings = inflects_dict[(tag, 2)]   
    target_keys = [key for key in inflects_dict if key[0].startswith(tag[:2]) and key[1] == 2]
    for key in target_keys:
        inflects_dict[key].extend(endings)

# verbs
endings = inflects_dict[('V00', 3)]
target_keys = [key for key in inflects_dict if key[0].startswith('V') and key[1] == 3]
for key in target_keys:
    inflects_dict[key].extend(endings)


#fixing V21, 4
endings = inflects_dict[('VPAR00', 4)]
inflects_dict[('V21', 4)] = endings

# fixing v8s
v8_tags = [('V81', 1), ('V81', 2), ('V81', 3), ('V82', 1), ('V82', 2), ('V82', 3), ('V83', 1), ('V83', 2), ('V83', 3)]
for tag in v8_tags:
    inflects_dict[tag] = []

# fixing VX0s
tags = ['V30', 'V50', 'V80']
for tag in tags:
    for n in range(1,4):
        endings = inflects_dict.get((tag, n), [])
        target_keys = [key for key in inflects_dict if key[0].startswith(tag[:2]) and key[1] == n]
        for key in target_keys:
            inflects_dict[key].extend(endings)


# any (V11, X) gets (VPAR10, X) and (VPAR00, X)
# any (V21, X) gets (VPAR20, X) and (VPAR00, X) ... and so on for 3 and 5
for n in [1,2,3,5]:
    for tag in inflects_dict:
        if tag[0] == f'V{n}1':
            k = tag[1]
            if ('VPAR00', k) in inflects_dict:
                inflects_dict[tag].extend(inflects_dict[('VPAR00', k)])
            if (f'VPAR{n}0', k) in inflects_dict:
                inflects_dict[tag].extend(inflects_dict[(f'VPAR{n}0', k)])


# any noun stem (N3_, 1) that doesn't have an ending should get " "
all_tags = list(set(x for info in stem_dict.values() for x in info)) # consider all stems, even if they don't have an ending
for tag in all_tags:
    if tag[0][:2] == 'N3':
        if tag[1] == 1:
            if tag in inflects_dict:
                inflects_dict[tag].append('')
            else:
                inflects_dict[tag] = ['']

# remove duplicates
for key, values in inflects_dict.items():
    inflects_dict[key] = list(set(values))