"""Hand arithmetic and measured integration counts for the MCP introduction."""

def counts(applications, tool_sets):
    custom = applications * tool_sets
    standard = applications + tool_sets
    return custom, standard, custom - standard


def main():
    for apps, sets in ((3, 4), (10, 20)):
        custom, standard, saved = counts(apps, sets)
        print(f"{apps}x{sets}: {apps}*{sets}={custom} custom connectors; {apps}+{sets}={standard} standard integrations; {custom}-{standard}={saved} fewer")


if __name__ == "__main__":
    main()
