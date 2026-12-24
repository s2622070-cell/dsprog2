import flet as ft
import requests

# 気象庁APIのエンドポイント
AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{}.json"

# カラーパレット（黒・白・金 ＋ 自然な緑）
BLACK_HEADER = "#0D0D0D"
BG_DARK = "#121618"
WHITE = "#FFFFFF"
GOLD = "#D4AF37"
GOLD_LIGHT = "#F0D879"
GREEN_LAND = "#2E7D32"       # 自然な緑（日本列島）
GREEN_SELECTED = "#43A047"   # 選択時の明るい緑
POPUP_BG = "#1A1A1A"
SUMMARY_BG = "#252525"

# 11地方の日本列島マップ配置 (center_code: (表示名, left, top, width, height))
JAPAN_MAP_LAYOUT = {
    "010100": ("北海道", 460, 15, 190, 120),
    "010200": ("東北", 450, 148, 135, 145),
    "010500": ("北陸", 335, 245, 108, 85),
    "010300": ("関東甲信", 450, 302, 145, 115),
    "010400": ("東海", 355, 338, 88, 95),
    "010600": ("近畿", 265, 338, 82, 105),
    "010700": ("中国", 155, 338, 102, 62),
    "010800": ("四国", 165, 410, 92, 55),
    "010900": ("九州北部", 55, 365, 90, 68),
    "011000": ("九州南部", 55, 442, 90, 75),
    "011100": ("沖縄", 30, 545, 125, 58),
}


def get_weather_icon(weather_code: str) -> str:
    """天気コードに応じた絵文字を返す関数"""
    if not weather_code:
        return "❓"
    head = str(weather_code)[0]
    if head == "1":
        return "☀️"
    elif head == "2":
        return "☁️"
    elif head == "3":
        return "☔"
    elif head == "4":
        return "⛄"
    return "🌤️"


def format_short_date(date_str: str) -> str:
    """YYYY-MM-DD を M/D 形式に変換して見やすくする"""
    parts = date_str.split("-")
    if len(parts) == 3:
        return f"{int(parts[1])}/{int(parts[2])}"
    return date_str


def main(page: ft.Page):
    page.title = "日本列島 天気予報アプリ"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.bgcolor = BG_DARK

    # 地域リストのJSONを取得
    try:
        area_data = requests.get(AREA_URL, timeout=10).json()
        centers = area_data.get("centers", {})
        offices = area_data.get("offices", {})
    except Exception as e:
        page.add(ft.Text(f"地域リストの取得に失敗しました: {e}", color=WHITE))
        return

    map_blocks = {}
    pref_chip_map = {}

    # ポップアップ内の要素
    popup_title = ft.Text("", size=20, weight=ft.FontWeight.BOLD, color=GOLD)
    sub_area_chips = ft.Row(wrap=True, spacing=6, run_spacing=6)
    today_summary = ft.Container(visible=False)
    forecast_row = ft.Row(
        spacing=10,
        expand=True,
        vertical_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    def make_card(date_str: str, icon_str: str, w_text: str, t_min: str, t_max: str):
        """横1列でスッキリ収まる見やすい天気予報カード"""
        short_date = format_short_date(date_str)
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        short_date,
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=BLACK_HEADER,
                    ),
                    ft.Container(height=2, bgcolor=GOLD, width=32),
                    ft.Text(icon_str, size=44),
                    ft.Text(
                        w_text,
                        size=11,
                        color="#222222",
                        text_align=ft.TextAlign.CENTER,
                        max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.Column(
                        controls=[
                            ft.Text(
                                f"最高 {t_max}°C",
                                color="#C62828",
                                size=13,
                                weight=ft.FontWeight.BOLD,
                            ),
                            ft.Text(
                                f"最低 {t_min}°C",
                                color="#1565C0",
                                size=13,
                                weight=ft.FontWeight.BOLD,
                            ),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=2,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                spacing=4,
            ),
            bgcolor=WHITE,
            border=ft.Border.all(1.5, GOLD),
            border_radius=12,
            padding=10,
            expand=True,
        )

    def fetch_forecast(area_code: str, area_name: str):
        """選択された地域の天気予報を取得してポップアップ内を更新する"""
        for code, chip in pref_chip_map.items():
            is_sel = code == area_code
            chip.bgcolor = GOLD if is_sel else BLACK_HEADER
            chip.content.color = BLACK_HEADER if is_sel else WHITE
            chip.content.weight = ft.FontWeight.BOLD if is_sel else ft.FontWeight.W_500

        popup_title.value = f"{area_name} ({area_code}) の天気予報"
        today_summary.visible = False
        forecast_row.controls.clear()
        forecast_row.controls.append(
            ft.Container(
                content=ft.ProgressRing(color=GOLD),
                alignment=ft.Alignment(0, 0),
                expand=True,
            )
        )
        page.update()

        try:
            url = FORECAST_URL.format(area_code)
            res = requests.get(url, timeout=10)
            res.raise_for_status()
            data = res.json()

            daily_items = []
            short_weathers = {}
            short_codes = {}
            short_temps = {}

            # 1. 短期予報（data[0]）の取得
            if len(data) > 0 and "timeSeries" in data[0]:
                ts_list = data[0]["timeSeries"]
                if len(ts_list) > 0:
                    st = ts_list[0]
                    area = st["areas"][0] if st.get("areas") else {}
                    weathers = area.get("weathers", [])
                    codes = area.get("weatherCodes", [])
                    for i, td in enumerate(st.get("timeDefines", [])):
                        d_str = td[:10]
                        if i < len(weathers):
                            short_weathers[d_str] = weathers[i]
                        if i < len(codes):
                            short_codes[d_str] = codes[i]

                if len(ts_list) > 2:
                    st_temp = ts_list[2]
                    t_area = st_temp["areas"][0] if st_temp.get("areas") else {}
                    temps = t_area.get("temps", [])
                    for i, td in enumerate(st_temp.get("timeDefines", [])):
                        d_str = td[:10]
                        if i < len(temps) and temps[i] != "":
                            short_temps.setdefault(d_str, []).append(temps[i])

            # 2. 週間予報（data[1]）がある場合はそちらをベースに統合
            if len(data) > 1 and "timeSeries" in data[1] and len(data[1]["timeSeries"]) >= 2:
                weekly_weather = data[1]["timeSeries"][0]
                weekly_temps = data[1]["timeSeries"][1]

                time_defines = weekly_weather.get("timeDefines", [])
                area_weather = weekly_weather["areas"][0] if weekly_weather.get("areas") else {}
                weather_codes = area_weather.get("weatherCodes", [])

                area_temps = weekly_temps["areas"][0] if weekly_temps.get("areas") else {}
                temps_min = area_temps.get("tempsMin", [])
                temps_max = area_temps.get("tempsMax", [])

                for i, td in enumerate(time_defines):
                    date_str = td[:10]
                    w_code = weather_codes[i] if i < len(weather_codes) else short_codes.get(date_str, "")
                    icon_str = get_weather_icon(w_code)
                    w_text = short_weathers.get(date_str, "—")

                    t_min = temps_min[i] if i < len(temps_min) and temps_min[i] != "" else "--"
                    t_max = temps_max[i] if i < len(temps_max) and temps_max[i] != "" else "--"

                    if t_min == "--" and t_max == "--" and date_str in short_temps:
                        vals = short_temps[date_str]
                        if len(vals) == 1:
                            t_max = vals[0]
                        elif len(vals) >= 2:
                            t_min = min(vals, key=lambda x: float(x))
                            t_max = max(vals, key=lambda x: float(x))

                    daily_items.append((date_str, icon_str, w_text, t_min, t_max))

            # 3. 週間予報がない地方は短期予報だけで構成
            elif short_weathers or short_codes:
                all_dates = sorted(set(list(short_weathers.keys()) + list(short_codes.keys())))
                for date_str in all_dates:
                    w_code = short_codes.get(date_str, "")
                    icon_str = get_weather_icon(w_code)
                    w_text = short_weathers.get(date_str, "—")
                    t_min, t_max = "--", "--"
                    if date_str in short_temps:
                        vals = short_temps[date_str]
                        if len(vals) == 1:
                            t_max = vals[0]
                        elif len(vals) >= 2:
                            t_min = min(vals, key=lambda x: float(x))
                            t_max = max(vals, key=lambda x: float(x))
                    daily_items.append((date_str, icon_str, w_text, t_min, t_max))

            if daily_items:
                # 最初の1日目を上部にコンパクト＆見やすく表示
                d0, icon0, w0, min0, max0 = daily_items[0]
                today_summary.content = ft.Row(
                    controls=[
                        ft.Text(icon0, size=44),
                        ft.Column(
                            controls=[
                                ft.Text(f"{d0} の天気", size=13, color=GOLD_LIGHT, weight=ft.FontWeight.BOLD),
                                ft.Text(w0, size=16, color=WHITE, weight=ft.FontWeight.BOLD, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                        ft.Row(
                            controls=[
                                ft.Text(f"最高 {max0}°C", size=17, color="#EF5350", weight=ft.FontWeight.BOLD),
                                ft.Text("/", size=17, color=GOLD),
                                ft.Text(f"最低 {min0}°C", size=17, color="#64B5F6", weight=ft.FontWeight.BOLD),
                            ],
                            spacing=8,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=14,
                )
                today_summary.bgcolor = SUMMARY_BG
                today_summary.border = ft.Border.all(1.5, GOLD)
                today_summary.border_radius = 12
                today_summary.padding = ft.Padding.only(left=16, right=16, top=10, bottom=10)
                today_summary.visible = True

                # 横1列に収まるように最大7日分を均等表示（スクロールなし）
                forecast_row.controls = [
                    make_card(d, ic, wt, tn, tx) for (d, ic, wt, tn, tx) in daily_items[:7]
                ]
            else:
                forecast_row.controls = [
                    ft.Text("予報データが見つかりませんでした。", color=WHITE)
                ]

        except Exception as e:
            forecast_row.controls = [
                ft.Text(f"天気情報の取得に失敗しました: {e}", color="#FF6B6B")
            ]

        page.update()

    def close_popup(e=None):
        """ポップアップを閉じる"""
        popup_overlay.visible = False
        for block in map_blocks.values():
            block.bgcolor = GREEN_LAND
            block.border = ft.Border.all(1.5, GOLD_LIGHT)
        page.update()

    # ポップアップサイズ（横1列のカードが見やすく収まるサイズ）
    def update_popup_size():
        w = page.width or 1100
        h = page.height or 750
        popup_box.width = max(780, w * 0.88)
        popup_box.height = max(460, h * 0.72)

    popup_box = ft.Container(
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        popup_title,
                        ft.Container(
                            content=ft.Row(
                                controls=[
                                    ft.Icon(ft.Icons.CLOSE, color=BLACK_HEADER, size=18),
                                    ft.Text("閉じる", color=BLACK_HEADER, weight=ft.FontWeight.BOLD, size=13),
                                ],
                                spacing=4,
                            ),
                            bgcolor=GOLD,
                            border_radius=8,
                            padding=ft.Padding.only(left=12, right=14, top=6, bottom=6),
                            ink=True,
                            on_click=close_popup,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Divider(height=1, color=GOLD),
                sub_area_chips,
                today_summary,
                ft.Container(
                    content=forecast_row,
                    expand=True,
                    padding=ft.Padding.only(top=4),
                ),
            ],
            expand=True,
            spacing=10,
        ),
        bgcolor=POPUP_BG,
        border=ft.Border.all(2, GOLD),
        border_radius=16,
        padding=20,
        shadow=ft.BoxShadow(
            spread_radius=4,
            blur_radius=24,
            color="#AA000000",
        ),
    )

    popup_overlay = ft.Container(
        content=ft.Row(
            controls=[
                ft.Column(
                    controls=[popup_box],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            ],
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor="#99000000",
        expand=True,
        visible=False,
    )

    def select_center(center_code: str):
        """日本地図上で地方をクリックしたときの処理"""
        center_info = centers.get(center_code, {})
        children = center_info.get("children", [])

        for code, block in map_blocks.items():
            if code == center_code:
                block.bgcolor = GREEN_SELECTED
                block.border = ft.Border.all(2.5, GOLD)
            else:
                block.bgcolor = GREEN_LAND
                block.border = ft.Border.all(1.5, GOLD_LIGHT)

        sub_area_chips.controls.clear()
        pref_chip_map.clear()
        first_office = None

        for office_code in children:
            o_info = offices.get(office_code)
            if not o_info:
                continue
            o_name = o_info.get("name", "")
            if first_office is None:
                first_office = (office_code, o_name)

            chip = ft.Container(
                content=ft.Text(
                    o_name,
                    color=WHITE,
                    size=12,
                    weight=ft.FontWeight.W_500,
                ),
                bgcolor=BLACK_HEADER,
                border=ft.Border.all(1, GOLD),
                border_radius=8,
                padding=ft.Padding.only(left=10, right=10, top=5, bottom=5),
                ink=True,
                on_click=lambda e, cc=office_code, nn=o_name: fetch_forecast(cc, nn),
            )
            pref_chip_map[office_code] = chip
            sub_area_chips.controls.append(chip)

        update_popup_size()
        popup_overlay.visible = True
        page.update()

        if first_office:
            fetch_forecast(first_office[0], first_office[1])

    # 11地方の日本列島マップの構築（自然な緑色）
    map_controls = []
    for code, (label, left, top, width, height) in JAPAN_MAP_LAYOUT.items():
        if code not in centers:
            continue
        block = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        label,
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color=WHITE,
                        text_align=ft.TextAlign.CENTER,
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            left=left,
            top=top,
            width=width,
            height=height,
            bgcolor=GREEN_LAND,
            border=ft.Border.all(1.5, GOLD_LIGHT),
            border_radius=10,
            shadow=ft.BoxShadow(
                spread_radius=1,
                blur_radius=6,
                color="#55000000",
            ),
            ink=True,
            on_click=lambda e, c=code: select_center(c),
        )
        map_blocks[code] = block
        map_controls.append(block)

    full_japan_map = ft.Container(
        content=ft.Column(
            controls=[
                ft.Text(
                    "日本列島から地方をクリックして天気予報を表示",
                    color=GOLD_LIGHT,
                    size=16,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Container(
                    content=ft.Stack(
                        controls=map_controls,
                        width=680,
                        height=620,
                    ),
                    bgcolor=BLACK_HEADER,
                    border=ft.Border.all(1.5, GOLD),
                    border_radius=16,
                    padding=16,
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=12,
        ),
        expand=True,
        padding=16,
    )

    # 上部ヘッダー（AppBar）
    page.appbar = ft.AppBar(
        leading=ft.Icon(ft.Icons.WB_SUNNY, color=GOLD),
        title=ft.Text(
            "日本列島 天気予報",
            color=WHITE,
            weight=ft.FontWeight.BOLD,
        ),
        bgcolor=BLACK_HEADER,
    )

    def on_resize(e):
        if popup_overlay.visible:
            update_popup_size()
            page.update()

    page.on_resize = on_resize

    page.add(
        ft.Stack(
            controls=[
                full_japan_map,
                popup_overlay,
            ],
            expand=True,
        )
    )


if __name__ == "__main__":
    ft.run(main)