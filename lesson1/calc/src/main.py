from dataclasses import field
import math
import flet as ft


@ft.control
class CalcButton(ft.Button):
    expand: int = field(default_factory=lambda: 1)
    style: ft.ButtonStyle = field(
        default_factory=lambda: ft.ButtonStyle(padding=ft.Padding.all(0))
    )


@ft.control
class DigitButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.WHITE_24
    color: ft.Colors = ft.Colors.WHITE


@ft.control
class ActionButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.ORANGE
    color: ft.Colors = ft.Colors.WHITE


@ft.control
class ExtraActionButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.BLUE_GREY_100
    color: ft.Colors = ft.Colors.BLACK


@ft.control
class SciButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.BLUE_GREY_700
    color: ft.Colors = ft.Colors.WHITE


@ft.control
class CalculatorApp(ft.Container):
    def init(self):
        self.reset()
        self.sci_mode = False
        self.width = 360
        self.bgcolor = ft.Colors.BLACK
        self.border_radius = ft.BorderRadius.all(20)
        self.padding = 20
        self.result = ft.Text(value="0", color=ft.Colors.WHITE, size=24, max_lines=1)

        self.sci_row_1 = ft.Row(
            visible=False,
            controls=[
                SciButton(content="sin", on_click=self.button_clicked),
                SciButton(content="cos", on_click=self.button_clicked),
                SciButton(content="tan", on_click=self.button_clicked),
                SciButton(content="π", on_click=self.button_clicked),
            ],
        )
        self.sci_row_2 = ft.Row(
            visible=False,
            controls=[
                SciButton(content="log10", on_click=self.button_clicked),
                SciButton(content="ln", on_click=self.button_clicked),
                SciButton(content="x²", on_click=self.button_clicked),
                SciButton(content="x^y", on_click=self.button_clicked),
            ],
        )

        self.content = ft.Column(
            controls=[
                ft.Row(
                    controls=[self.result],
                    alignment=ft.MainAxisAlignment.END,
                ),
                self.sci_row_1,
                self.sci_row_2,
                ft.Row(
                    controls=[
                        ExtraActionButton(content="AC", on_click=self.button_clicked),
                        ExtraActionButton(content="+/-", on_click=self.button_clicked),
                        ExtraActionButton(content="%", on_click=self.button_clicked),
                        ActionButton(content="/", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        DigitButton(content="7", on_click=self.button_clicked),
                        DigitButton(content="8", on_click=self.button_clicked),
                        DigitButton(content="9", on_click=self.button_clicked),
                        ActionButton(content="*", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        DigitButton(content="4", on_click=self.button_clicked),
                        DigitButton(content="5", on_click=self.button_clicked),
                        DigitButton(content="6", on_click=self.button_clicked),
                        ActionButton(content="-", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        DigitButton(content="1", on_click=self.button_clicked),
                        DigitButton(content="2", on_click=self.button_clicked),
                        DigitButton(content="3", on_click=self.button_clicked),
                        ActionButton(content="+", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        ExtraActionButton(content="Sci", on_click=self.toggle_sci_mode),
                        DigitButton(content="0", on_click=self.button_clicked),
                        DigitButton(content=".", on_click=self.button_clicked),
                        ActionButton(content="=", on_click=self.button_clicked),
                    ]
                ),
            ]
        )

    def toggle_sci_mode(self, e):
        self.sci_mode = not self.sci_mode
        self.sci_row_1.visible = self.sci_mode
        self.sci_row_2.visible = self.sci_mode
        e.control.content = "Std" if self.sci_mode else "Sci"
        self.width = 400 if self.sci_mode else 360
        self.update()

    def button_clicked(self, e):
        data = e.control.content

        if data == "AC":
            self.result.value = "0"
            self.reset()
            self.update()
            return

        # Error状態からの復帰時はリセットしてから入力を続行
        if self.result.value == "Error":
            self.result.value = "0"
            self.reset()

        if data in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "."):
            if data == "." and "." in self.result.value and not self.new_operand:
                return
            if self.result.value == "0" or self.new_operand:
                if data == "0":
                    self.result.value = "0"
                    self.new_operand = False
                elif data == ".":
                    self.result.value = "0."
                    self.new_operand = False
                else:
                    self.result.value = data
                    self.new_operand = False
            else:
                self.result.value += data

        elif data == "π":
            self.result.value = str(round(math.pi, 10))
            self.new_operand = True  # 定数入力後は次の数字で上書き

        elif data in ("+", "-", "*", "/", "x^y"):
            try:
                current_val = float(self.result.value)
            except ValueError:
                self.set_error()
                return

            # 演算子の連続押し対策
            if not self.new_operand:
                self.result.value = self.calculate(
                    self.operand1, current_val, self.operator
                )
            self.operator = data
            if self.result.value == "Error":
                self.operand1 = 0
            else:
                self.operand1 = float(self.result.value)
            self.new_operand = True

        elif data == "=":
            try:
                current_val = float(self.result.value)
            except ValueError:
                self.set_error()
                return

            self.result.value = self.calculate(
                self.operand1, current_val, self.operator
            )
            self.reset()

        elif data == "%":
            try:
                val = float(self.result.value) / 100
                self.result.value = str(self.format_number(round(val, 10)))
                self.new_operand = True  # 途中の演算状態を維持
            except ValueError:
                self.set_error()
                return

        elif data == "+/-":
            try:
                val = float(self.result.value)
                if val != 0:
                    self.result.value = str(self.format_number(-val))
            except ValueError:
                self.set_error()
                return

        elif data in ("sin", "cos", "tan", "log10", "ln", "x²"):
            try:
                current_val = float(self.result.value)
            except ValueError:
                self.set_error()
                return

            self.result.value = self.calculate_sci(current_val, data)
            self.new_operand = True

        self.update()

    def set_error(self):
        self.result.value = "Error"
        self.reset()
        self.update()

    def calculate_sci(self, value: float, func: str):
        try:
            if func == "sin":
                res = math.sin(math.radians(value))
            elif func == "cos":
                res = math.cos(math.radians(value))
            elif func == "tan":
                # 90度, 270度などの不連続点を浮動小数点誤差を考慮して判定
                if abs(math.cos(math.radians(value))) < 1e-12:
                    return "Error"
                res = math.tan(math.radians(value))
            elif func == "log10":
                if value <= 0:
                    return "Error"
                res = math.log10(value)
            elif func == "ln":
                if value <= 0:
                    return "Error"
                res = math.log(value)
            elif func == "x²":
                res = value ** 2
            else:
                return "Error"

            if abs(res) < 1e-12:
                res = 0
            else:
                res = round(res, 10)
            return str(self.format_number(res))
        except (ValueError, OverflowError):
            return "Error"

    def format_number(self, num):
        if isinstance(num, float) and num.is_integer():
            return int(num)
        return num

    def calculate(self, operand1, operand2, operator):
        try:
            if operator == "+":
                res = operand1 + operand2
            elif operator == "-":
                res = operand1 - operand2
            elif operator == "*":
                res = operand1 * operand2
            elif operator == "/":
                if operand2 == 0:
                    return "Error"
                res = operand1 / operand2
            elif operator == "x^y":
                res = operand1 ** operand2
            else:
                return "0"

            if isinstance(res, complex):
                return "Error"
            if isinstance(res, float) and abs(res) < 1e-12:
                res = 0
            elif isinstance(res, float):
                res = round(res, 10)
            return str(self.format_number(res))
        except (ValueError, ZeroDivisionError, OverflowError):
            return "Error"

    def reset(self):
        self.operator = "+"
        self.operand1 = 0
        self.new_operand = True


def main(page: ft.Page):
    page.title = "科学計算モード付き電卓"
    calc = CalculatorApp()
    page.add(calc)


if __name__ == "__main__":
    ft.run(main)
