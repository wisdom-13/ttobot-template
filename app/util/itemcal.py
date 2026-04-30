def addItem(inventory, item_to_add):
    inventory_list = inventory.split(", ") if inventory else []

    for i in range(len(inventory_list)):
        item = inventory_list[i]
        if item.startswith(item_to_add):
            count_start_index = item.find("(") + 1
            count_end_index = item.find(")")

            current_count = int(item[count_start_index:count_end_index])
            updated_count = current_count + 1

            inventory_list[i] = f"{item_to_add}({updated_count})"
            break
    else:
        inventory_list.append(f"{item_to_add}(1)")

    updated_inventory = ", ".join(
        inventory_list) if inventory_list else f"{item_to_add}(1)"
    return updated_inventory


def removeItem(inventory, item_to_remove):
    inventory_list = inventory.split(", ") if inventory else []

    for i in range(len(inventory_list)):
        item = inventory_list[i]
        if item.startswith(item_to_remove):
            count_start_index = item.find("(") + 1
            count_end_index = item.find(")")

            current_count = int(item[count_start_index:count_end_index])

            if current_count > 1:
                updated_count = current_count - 1
                inventory_list[i] = f"{item_to_remove}({updated_count})"
                break
            else:
                del (inventory_list[i])
                break

    updated_inventory = ", ".join(
        inventory_list) if inventory_list else "-"
    return updated_inventory
