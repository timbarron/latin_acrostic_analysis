import seaborn as sns
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

def plt_line_sim(acro_dict, valid_acros, title=False):
    line_nums = [key[2] for key in acro_dict.keys()]  
    sim_scores = list(acro_dict.values())
    words = [key[0] for key in acro_dict.keys()]    
    
    plt.figure(figsize=(10,6))
    
    # split valid vs invalid
    valid_mask = [word.lower() in valid_acros for word in words]
    
    # plot invalid (dark red, no label)
    plt.scatter(
        [x for x, v in zip(line_nums, valid_mask) if not v],
        [y for y, v in zip(sim_scores, valid_mask) if not v],
        color="darkred", alpha=0.7
    )
    
    # plot valid (blue, single label)
    plt.scatter(
        [x for x, v in zip(line_nums, valid_mask) if v],
        [y for y, v in zip(sim_scores, valid_mask) if v],
        color="blue", alpha=0.7, label="Valid Acrostics"
    )
    
    # annotate all points
    for x, y, word in zip(line_nums, sim_scores, words):
        plt.text(x + 13, y, word, fontsize=9, ha="left", va="center")
    
    if title:
        plt.title(title, fontsize=14, pad=15)
    plt.xlabel("Initial Line Number", fontsize=12)
    plt.ylabel("Similarity Score", fontsize=12)
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.show()