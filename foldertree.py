import os

def is_hidden(path):
    """Check if a file or folder is hidden."""
    name = os.path.basename(path)
    return name.startswith('.')

def generate_tree(root_dir, prefix=""):
    """
    Generate a tree structure for the given directory.
    Returns a list of strings (each line of the tree).
    """
    tree_lines = []

    try:
        entries = [
            e for e in os.listdir(root_dir)
            if not is_hidden(os.path.join(root_dir, e))
        ]
    except PermissionError:
        return [prefix + "└── [Permission Denied]"]

    entries.sort()

    for index, entry in enumerate(entries):
        path = os.path.join(root_dir, entry)
        is_last = index == len(entries) - 1

        connector = "└── " if is_last else "├── "
        tree_lines.append(prefix + connector + entry)

        if os.path.isdir(path):
            extension = "    " if is_last else "│   "
            tree_lines.extend(
                generate_tree(path, prefix + extension)
            )

    return tree_lines


def save_tree_to_txt(root_dir, output_file="folder_tree.txt"):
    tree = [os.path.abspath(root_dir)]
    tree.extend(generate_tree(root_dir))

    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(tree))

    print(f"Folder tree saved to: {output_file}")


if __name__ == "__main__":
    # Change this to the directory you want
    ROOT_DIRECTORY = "."

    # Change output filename if you want
    OUTPUT_FILE = "folder_tree.txt"

    save_tree_to_txt(ROOT_DIRECTORY, OUTPUT_FILE)
