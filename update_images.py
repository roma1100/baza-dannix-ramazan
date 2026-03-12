import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "gameshop.settings")
import django
django.setup()

from gameshop.mongo import get_games_collection
col = get_games_collection()

images = {
    "Cyberpunk 2077":          "https://newcdn.igromania.ru/mnt/games/4/9/4/a/d/0/14727/73f7677257f9bfa6_original.webp",
    "The Witcher 3: Wild Hunt": "https://cdn2.unrealengine.com/egs-thewitcher3redkit-cdprojektred-dlc-s1-2560x1440-a65f0eb69f14.jpg?resize=1&w=480&h=270&quality=medium",
    "Red Dead Redemption 2":   "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/1174180/capsule_616x353.jpg?t=1759502961",
    "Elden Ring":              "https://i.ytimg.com/vi/JldMvQMO_5U/hq720.jpg?sqp=-oaymwEhCK4FEIIDSFryq4qpAxMIARUAAAAAGAElAADIQj0AgKJD&rs=AOn4CLBMWbB4SGddM540ALABGCJ-3fEcLw",
    "GTA V":                   "https://cdn1.epicgames.com/offer/b0cd075465c44f87be3b505ac04a2e46/EGS_GrandTheftAutoVEnhanced_RockstarNorth_S1_2560x1440-906d8ae76a91aafc60b1a54c23fab496",
    "Counter-Strike 2":        "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/730/capsule_616x353.jpg?t=1749053861",
    "Minecraft":               "minecraft.jpg",
    "God of War: Ragnarök":    "https://i.ytimg.com/vi/EE-4GvjKcfs/hq720.jpg?sqp=-oaymwEhCK4FEIIDSFryq4qpAxMIARUAAAAAGAElAADIQj0AgKJD&rs=AOn4CLDQxnjSBFV5Lul_5o70Lx41B6EZTw",
}

for title, image in images.items():
    result = col.update_one({"title": title}, {"$set": {"image": image}})
    status = "✓" if result.modified_count else "—"
    print(f"{status} {title}")