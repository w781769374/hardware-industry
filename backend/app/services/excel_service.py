# -*- coding: utf-8 -*-
"""
Excel服务模块
处理Excel导出相关的业务逻辑
"""

import io
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.worksheet.table import Table, TableStyleInfo

from app.models.models import Customer, DeliveryOrder, Inventory, Product, Statement
from app.services.ledger_service import LedgerService


class ExcelService:
    """Excel服务类"""

    def __init__(self):
        # 定义样式
        self.header_font = Font(name="微软雅黑", size=12, bold=True, color="FFFFFF")
        self.header_fill = PatternFill(
            start_color="366092", end_color="366092", fill_type="solid"
        )
        self.data_font = Font(name="微软雅黑", size=10)
        self.border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )
        self.center_alignment = Alignment(horizontal="center", vertical="center")
        self.left_alignment = Alignment(horizontal="left", vertical="center")
        self.right_alignment = Alignment(horizontal="right", vertical="center")

    def _apply_header_style(self, cell):
        """应用表头样式"""
        cell.font = self.header_font
        cell.fill = self.header_fill
        cell.alignment = self.center_alignment
        cell.border = self.border

    def _apply_data_style(self, cell, alignment=None):
        """应用数据样式"""
        cell.font = self.data_font
        cell.alignment = alignment or self.left_alignment
        cell.border = self.border

    def _display_number(self, value):
        """Return integral numbers as int so Excel does not show a dangling decimal point."""
        if value is None:
            return 0
        numeric = Decimal(str(value))
        if numeric == numeric.to_integral_value():
            return int(numeric)
        return float(numeric)

    def _configure_a4_print(self, ws, print_area: str) -> None:
        """Make exported forms open ready for A4 landscape printing."""
        ws.print_area = print_area
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.page_margins.left = 0.15
        ws.page_margins.right = 0.15
        ws.page_margins.top = 0.25
        ws.page_margins.bottom = 0.25
        ws.page_margins.header = 0.1
        ws.page_margins.footer = 0.1
        ws.sheet_view.view = "pageLayout"

    def export_delivery_order_excel(self, order: DeliveryOrder) -> bytes:
        """导出送货单明细，版式接近纸质送货单。"""
        wb = Workbook()
        ws = wb.active
        ws.title = "送货单"

        widths = {
            "A": 6,
            "B": 18,
            "C": 18,
            "D": 28,
            "E": 12,
            "F": 10,
            "G": 10,
            "H": 10,
            "I": 10,
            "J": 14,
            "K": 14,
        }
        for col, width in widths.items():
            ws.column_dimensions[col].width = width

        normal_font = Font(name="宋体", size=10)
        bold_font = Font(name="宋体", size=10, bold=True)

        ws.merge_cells("A1:K1")
        ws["A1"] = "东莞市文灿精密五金制品有限公司"
        ws["A1"].font = Font(name="宋体", size=18, bold=True)
        ws["A1"].alignment = self.center_alignment

        ws.merge_cells("A2:K2")
        ws["A2"] = "ADD：长安镇上沙福安街18号109        TED:186 6686 6311"
        ws["A2"].font = Font(name="宋体", size=11, bold=True)
        ws["A2"].alignment = self.center_alignment

        ws.merge_cells("A3:K3")
        ws["A3"] = "送  货  单"
        ws["A3"].font = Font(name="宋体", size=16, bold=True)
        ws["A3"].alignment = self.center_alignment

        customer = order.customer
        delivery_date = (
            order.delivery_date.date()
            if hasattr(order.delivery_date, "date")
            else order.delivery_date
        )
        order_date = (
            order.order_date.date()
            if hasattr(order.order_date, "date")
            else order.order_date
        )
        info_rows = [
            (
                "客户名称：",
                customer.name if customer else "",
                "",
                "",
                "",
                "",
                "",
                "单    号：",
                order.order_no,
            ),
            (
                "客户地址：",
                customer.address if customer else "",
                "",
                "",
                "",
                "",
                "",
                "送货日期：",
                delivery_date or order_date or "",
            ),
        ]
        for row_index, row_data in enumerate(info_rows, 4):
            for col_index, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_index, column=col_index, value=value)
                cell.font = bold_font if col_index in (1, 8) else normal_font
                cell.alignment = self.left_alignment

        header_row = 6
        headers = [
            "序号",
            "采购单号",
            "客户料号",
            "品名规格",
            "订单数量(pcs)",
            "已出货数量",
            "现出货数量(pcs)",
            "未出货数量(pcs)",
            "单位",
            "包装明细",
            "备注",
        ]
        for col_index, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col_index, value=header)
            cell.font = bold_font
            cell.alignment = self.center_alignment
            cell.border = self.border

        current_row = header_row + 1
        total_quantity = 0
        for index, item in enumerate(order.items or [], 1):
            product = item.product
            quantity = self._display_number(item.quantity or 0)
            total_quantity += quantity
            values = [
                index,
                "",
                product.product_code if product else "",
                f"{product.name if product else ''} {product.specification if product and product.specification else ''}".strip(),
                quantity,
                0,
                quantity,
                0,
                product.unit if product else "",
                "",
                item.remark or "",
            ]
            for col_index, value in enumerate(values, 1):
                cell = ws.cell(row=current_row, column=col_index, value=value)
                cell.font = normal_font
                cell.alignment = (
                    self.center_alignment if col_index != 4 else self.left_alignment
                )
                cell.border = self.border
                if col_index in (5, 6, 7, 8):
                    cell.number_format = "General"
            current_row += 1

        total_row = current_row
        ws.merge_cells(
            start_row=total_row, start_column=1, end_row=total_row, end_column=4
        )
        ws.cell(row=total_row, column=1, value="合计（RMB）大写：")
        ws.cell(
            row=total_row, column=5, value=self._display_number(total_quantity)
        ).number_format = "General"
        ws.cell(
            row=total_row, column=7, value=self._display_number(total_quantity)
        ).number_format = "General"
        ws.merge_cells(
            start_row=total_row, start_column=8, end_row=total_row, end_column=11
        )
        ws.cell(
            row=total_row,
            column=8,
            value=f"总金额：¥{float(order.total_amount or 0):,.2f}",
        )
        for row in ws.iter_rows(
            min_row=total_row, max_row=total_row, min_col=1, max_col=11
        ):
            for cell in row:
                cell.font = bold_font
                cell.alignment = self.center_alignment
                cell.border = self.border

        note_row = total_row + 1
        ws.merge_cells(
            start_row=note_row, start_column=1, end_row=note_row, end_column=11
        )
        note_cell = ws.cell(
            row=note_row,
            column=1,
            value="温馨提示：如以上货物有异议，请于三天内提出，超期则作默认。",
        )
        note_cell.font = bold_font
        note_cell.border = self.border

        sign_row = note_row + 3
        ws.cell(row=sign_row, column=1, value="审核：").font = Font(
            name="宋体", size=16, bold=True
        )
        ws.cell(row=sign_row, column=4, value="制表：").font = Font(
            name="宋体", size=16, bold=True
        )
        ws.cell(row=sign_row, column=8, value="收货单位：").font = Font(
            name="宋体", size=16, bold=True
        )
        self._configure_a4_print(ws, f"A1:K{sign_row}")

        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        excel_buffer.seek(0)
        return excel_buffer.getvalue()

    def export_statement_excel(self, statement_data: Dict[str, Any]) -> bytes:
        """导出对账单Excel"""
        wb = Workbook()
        ws = wb.active
        ws.title = "对账单"

        # 设置列宽
        column_widths = {
            "A": 12,
            "B": 15,
            "C": 20,
            "D": 15,
            "E": 12,
            "F": 15,
            "G": 15,
            "H": 20,
            "I": 15,
            "J": 15,
        }
        for col, width in column_widths.items():
            ws.column_dimensions[col].width = width

        # 标题行
        ws.merge_cells("A1:J1")
        title_cell = ws["A1"]
        title_cell.value = "对  账  单"
        title_cell.font = Font(name="微软雅黑", size=16, bold=True)
        title_cell.alignment = self.center_alignment

        # 对账单信息
        statement = statement_data["statement"]
        customer = statement.customer
        delivery_orders = statement_data["delivery_orders"]

        # 基本信息
        info_rows = [
            ["客户名称:", customer.name, "", "对账单号:", statement.statement_no],
            [
                "联系人:",
                customer.contact_person or "",
                "",
                "对账期间:",
                f"{statement.period_start.date()} 至 {statement.period_end.date()}",
            ],
            ["联系电话:", customer.phone or "", "", "状态:", statement.status],
            [
                "地址:",
                customer.address or "",
                "",
                "确认日期:",
                statement.confirmed_at.date() if statement.confirmed_at else "",
            ],
            ["", "", "", "总金额:", f"¥{statement.total_amount:,.2f}"],
        ]

        for i, row_data in enumerate(info_rows, 3):
            for j, value in enumerate(row_data, 1):
                cell = ws.cell(row=i, column=j, value=value)
                if j in [1, 4]:  # 标签列
                    cell.font = Font(name="微软雅黑", size=11, bold=True)
                else:
                    cell.font = self.data_font
                cell.alignment = self.left_alignment

        # 空行
        current_row = 8

        # 表头
        headers = [
            "送货单号",
            "送货日期",
            "产品名称",
            "规格型号",
            "单位",
            "数量",
            "单价",
            "金额",
            "备注",
        ]
        for i, header in enumerate(headers, 1):
            cell = ws.cell(row=current_row, column=i, value=header)
            self._apply_header_style(cell)

        current_row += 1

        # 数据行
        total_amount = 0
        for order in delivery_orders:
            for item in order.items:
                row_data = [
                    order.order_no,
                    order.order_date.date(),
                    item.product.name,
                    item.product.specification or "",
                    item.product.unit,
                    item.quantity,
                    item.unit_price,
                    item.amount,
                    item.remark or "",
                ]

                for i, value in enumerate(row_data, 1):
                    cell = ws.cell(row=current_row, column=i, value=value)
                    self._apply_data_style(cell)

                    # 数值格式
                    if i in [6, 7, 8]:  # 数量、单价、金额
                        cell.number_format = "#,##0.00"
                        cell.alignment = self.right_alignment

                total_amount += float(item.amount)
                current_row += 1

        # 合计行
        ws.cell(row=current_row, column=7, value="合计:").font = Font(
            name="微软雅黑", size=11, bold=True
        )
        ws.cell(row=current_row, column=8, value=total_amount).font = Font(
            name="微软雅黑", size=11, bold=True
        )
        ws.cell(row=current_row, column=8).number_format = "¥#,##0.00"
        ws.cell(row=current_row, column=8).alignment = self.right_alignment

        # 添加边框
        for row in ws.iter_rows(min_row=8, max_row=current_row, min_col=1, max_col=9):
            for cell in row:
                cell.border = self.border

        # 添加备注区域
        current_row += 2
        ws.cell(row=current_row, column=1, value="备注:").font = Font(
            name="微软雅黑", size=11, bold=True
        )
        if statement.remark:
            ws.cell(row=current_row, column=2, value=statement.remark).font = (
                self.data_font
            )

        # 签字区域
        current_row += 3
        signature_rows = [
            ["客户确认签字:", "", "", "", "供方确认签字:", ""],
            ["日期:", "", "", "", "日期:", ""],
        ]

        for i, row_data in enumerate(signature_rows, current_row):
            for j, value in enumerate(row_data, 1):
                if value:
                    cell = ws.cell(row=i, column=j, value=value)
                    cell.font = Font(name="微软雅黑", size=11)
                    cell.alignment = self.left_alignment

        # 保存到字节流
        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        excel_buffer.seek(0)

        return excel_buffer.getvalue()

    def export_statement_excel(self, statement_data: Dict[str, Any]) -> bytes:
        """导出月份对账单，版式参考客户提供的 Excel。"""
        wb = Workbook()
        ws = wb.active
        ws.title = "对账单"

        widths = {
            "A": 6,
            "B": 11,
            "C": 18,
            "D": 18,
            "E": 38,
            "F": 10,
            "G": 10,
            "H": 13,
            "I": 18,
        }
        for col, width in widths.items():
            ws.column_dimensions[col].width = width

        statement = statement_data["statement"]
        customer = statement_data.get("customer") or statement.customer
        delivery_orders = statement_data["delivery_orders"]

        title_font = Font(name="宋体", size=22, bold=True)
        subtitle_font = Font(name="宋体", size=11, bold=True)
        header_font = Font(name="宋体", size=10, bold=True)
        normal_font = Font(name="宋体", size=10)
        amount_font = Font(name="宋体", size=10, bold=True)

        ws.merge_cells("A1:I1")
        ws["A1"] = "东莞市文灿精密五金制品有限公司"
        ws["A1"].font = title_font
        ws["A1"].alignment = self.center_alignment

        ws.merge_cells("A2:I2")
        ws["A2"] = "TEL： 186 6686 6311        ADD： 东莞市长安镇上沙福安街18号109"
        ws["A2"].font = subtitle_font
        ws["A2"].alignment = self.center_alignment

        ws.merge_cells("A3:I3")
        ws["A3"] = (
            f"{statement.period_start.year}-{statement.period_start.month:02d}月份对账单"
        )
        ws["A3"].font = Font(name="宋体", size=16, bold=True)
        ws["A3"].alignment = self.center_alignment

        ws.merge_cells("A4:E4")
        ws["A4"] = f"TO： {customer.name if customer else ''}"
        ws["A4"].font = subtitle_font
        ws.merge_cells("A5:C5")
        ws["A5"] = (
            f"ATTN： {customer.contact_person if customer and customer.contact_person else ''}"
        )
        ws["A5"].font = subtitle_font
        ws.merge_cells("G5:I5")
        ws["G5"] = f"制表日期： {datetime.now().strftime('%Y年%m月%d日')}"
        ws["G5"].font = subtitle_font
        ws["G5"].alignment = self.center_alignment

        header_row = 6
        headers = [
            "序号",
            "送货日期",
            "送货单号",
            "采购单号",
            "品名规格",
            "送货数量",
            "单价",
            "金额(RMB)",
            "备注",
        ]
        for col_index, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col_index, value=header)
            cell.font = header_font
            cell.alignment = self.center_alignment
            cell.border = self.border

        current_row = header_row + 1
        line_no = 1
        total_amount = 0
        for order in delivery_orders:
            for item in order.items:
                product = item.product
                delivery_date = (
                    order.order_date.date()
                    if hasattr(order.order_date, "date")
                    else order.order_date
                )
                amount = float(item.amount or 0)
                total_amount += amount
                row_data = [
                    line_no,
                    delivery_date,
                    order.order_no,
                    item.remark or "",
                    f"{product.product_code if product else ''}  {product.name if product else ''} {product.specification if product and product.specification else ''}".strip(),
                    self._display_number(item.quantity or 0),
                    self._display_number(item.unit_price or 0),
                    self._display_number(amount),
                    order.remark or "",
                ]
                for col_index, value in enumerate(row_data, 1):
                    cell = ws.cell(row=current_row, column=col_index, value=value)
                    cell.font = normal_font
                    cell.alignment = (
                        self.center_alignment if col_index != 5 else self.left_alignment
                    )
                    cell.border = self.border
                    if col_index == 2:
                        cell.number_format = "yyyy-mm-dd"
                    if col_index == 6:
                        cell.number_format = "General"
                    if col_index in (7, 8):
                        cell.number_format = "General"
                        cell.alignment = self.right_alignment
                line_no += 1
                current_row += 1

        total_row = current_row + 1
        ws.merge_cells(
            start_row=total_row, start_column=1, end_row=total_row, end_column=6
        )
        ws.cell(row=total_row, column=1, value="")
        ws.cell(row=total_row, column=8, value=total_amount)
        ws.cell(row=total_row, column=8).font = amount_font
        ws.cell(row=total_row, column=8).number_format = "¥#,##0.00"
        ws.cell(row=total_row, column=8).alignment = self.right_alignment
        ws.cell(row=total_row, column=7, value="总金额").font = amount_font
        ws.cell(row=total_row, column=7).alignment = self.center_alignment
        for row in ws.iter_rows(
            min_row=total_row, max_row=total_row, min_col=1, max_col=9
        ):
            for cell in row:
                cell.border = self.border

        sign_row = total_row + 3
        ws.merge_cells(
            start_row=sign_row, start_column=1, end_row=sign_row, end_column=2
        )
        ws.cell(row=sign_row, column=1, value="审核：").font = Font(
            name="宋体", size=16, bold=True
        )
        ws.merge_cells(
            start_row=sign_row, start_column=3, end_row=sign_row, end_column=5
        )
        ws.cell(row=sign_row, column=3, value="制表： 李怡琪").font = Font(
            name="宋体", size=16, bold=True
        )
        ws.merge_cells(
            start_row=sign_row, start_column=6, end_row=sign_row, end_column=9
        )
        ws.cell(row=sign_row, column=6, value="客户回签：").font = Font(
            name="宋体", size=16, bold=True
        )
        self._configure_a4_print(ws, f"A1:I{sign_row}")

        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        excel_buffer.seek(0)
        return excel_buffer.getvalue()

    def export_ledger_excel(self, ledger_data: Dict[str, Any]) -> bytes:
        """导出来往账Excel"""
        wb = Workbook()

        # 往来账汇总表
        ws_summary = wb.active
        ws_summary.title = "往来账汇总"

        # 设置列宽
        summary_widths = {
            "A": 8,
            "B": 20,
            "C": 15,
            "D": 15,
            "E": 15,
            "F": 15,
            "G": 15,
            "H": 15,
            "I": 15,
            "J": 15,
        }
        for col, width in summary_widths.items():
            ws_summary.column_dimensions[col].width = width

        # 标题
        ws_summary.merge_cells("A1:J1")
        title_cell = ws_summary["A1"]
        title_cell.value = "客 户 往 来 账 汇 总 表"
        title_cell.font = Font(name="微软雅黑", size=16, bold=True)
        title_cell.alignment = self.center_alignment

        # 表头
        summary_headers = [
            "序号",
            "客户名称",
            "客户编码",
            "联系人",
            "联系电话",
            "欠款金额",
            "对账单数",
            "最后对账日期",
            "最后送货日期",
            "备注",
        ]

        for i, header in enumerate(summary_headers, 1):
            cell = ws_summary.cell(row=3, column=i, value=header)
            self._apply_header_style(cell)

        # 数据行
        ledger_summary = ledger_data["ledger_summary"]
        for idx, customer in enumerate(ledger_summary, 1):
            row_data = [
                idx,
                customer["customer_name"],
                customer["customer_code"] or "",
                customer["contact_person"] or "",
                customer["phone"] or "",
                customer["total_receivable"],
                customer["statement_count"],
                (
                    customer["last_statement_date"][:10]
                    if customer["last_statement_date"]
                    else ""
                ),
                (
                    customer["last_delivery_date"][:10]
                    if customer["last_delivery_date"]
                    else ""
                ),
                "有欠款" if customer["has_outstanding"] else "无欠款",
            ]

            for i, value in enumerate(row_data, 1):
                cell = ws_summary.cell(row=idx + 3, column=i, value=value)
                self._apply_data_style(cell)

                # 数值格式
                if i == 6:  # 欠款金额
                    cell.number_format = "¥#,##0.00"
                    cell.alignment = self.right_alignment

        # 合计行
        total_row = len(ledger_summary) + 4
        ws_summary.cell(row=total_row, column=5, value="合计:").font = Font(
            name="微软雅黑", size=11, bold=True
        )
        total_amount = sum(customer["total_receivable"] for customer in ledger_summary)
        ws_summary.cell(row=total_row, column=6, value=total_amount).font = Font(
            name="微软雅黑", size=11, bold=True
        )
        ws_summary.cell(row=total_row, column=6).number_format = "¥#,##0.00"
        ws_summary.cell(row=total_row, column=6).alignment = self.right_alignment

        # 账龄分析表
        ws_aging = wb.create_sheet("账龄分析")

        # 设置列宽
        aging_widths = {
            "A": 8,
            "B": 20,
            "C": 15,
            "D": 15,
            "E": 15,
            "F": 15,
            "G": 15,
            "H": 15,
            "I": 15,
            "J": 15,
            "K": 15,
            "L": 15,
        }
        for col, width in aging_widths.items():
            ws_aging.column_dimensions[col].width = width

        # 标题
        ws_aging.merge_cells("A1:L1")
        aging_title = ws_aging["A1"]
        aging_title.value = "账 龄 分 析 表"
        aging_title.font = Font(name="微软雅黑", size=16, bold=True)
        aging_title.alignment = self.center_alignment

        # 表头
        aging_headers = [
            "序号",
            "客户名称",
            "总欠款",
            "当期",
            "超期1-30天",
            "超期31-60天",
            "超期61-90天",
            "超期91-180天",
            "超期180天以上",
            "总超期",
            "超期占比",
            "风险等级",
        ]

        for i, header in enumerate(aging_headers, 1):
            cell = ws_aging.cell(row=3, column=i, value=header)
            self._apply_header_style(cell)

        # 数据行
        aging_analysis = ledger_data["aging_analysis"]
        for idx, aging in enumerate(aging_analysis, 1):
            # 计算风险等级
            overdue_percentage = aging.get("overdue_percentage", 0)
            if overdue_percentage >= 80:
                risk_level = "高风险"
            elif overdue_percentage >= 50:
                risk_level = "中风险"
            else:
                risk_level = "低风险"

            row_data = [
                idx,
                aging["customer_name"],
                aging["total_receivable"],
                aging["current_amount"],
                aging["overdue_30_days"],
                aging["overdue_60_days"],
                aging["overdue_90_days"],
                aging["overdue_180_days"],
                aging["overdue_over_180_days"],
                aging.get("total_overdue", 0),
                f"{overdue_percentage:.1f}%",
                risk_level,
            ]

            for i, value in enumerate(row_data, 1):
                cell = ws_aging.cell(row=idx + 3, column=i, value=value)
                self._apply_data_style(cell)

                # 数值格式
                if i in [3, 4, 5, 6, 7, 8, 9, 10]:  # 金额列
                    cell.number_format = "¥#,##0.00"
                    cell.alignment = self.right_alignment

        # 创建往来账明细表（如果存在客户明细）
        if "customer_detail" in ledger_data and ledger_data["customer_detail"]:
            ws_detail = wb.create_sheet("往来账明细")

            customer_detail = ledger_data["customer_detail"]

            # 设置列宽
            detail_widths = {
                "A": 12,
                "B": 15,
                "C": 20,
                "D": 15,
                "E": 15,
                "F": 15,
                "G": 15,
                "H": 20,
            }
            for col, width in detail_widths.items():
                ws_detail.column_dimensions[col].width = width

            # 标题
            ws_detail.merge_cells("A1:H1")
            detail_title = ws_detail["A1"]
            detail_title.value = f"{customer_detail['customer_name']} - 往来账明细表"
            detail_title.font = Font(name="微软雅黑", size=14, bold=True)
            detail_title.alignment = self.center_alignment

            # 期间信息
            period_info = f"期间: {customer_detail['period_start']} 至 {customer_detail['period_end']}"
            ws_detail.cell(row=2, column=1, value=period_info).font = self.data_font

            # 期初期末余额
            balance_info = f"期初余额: ¥{customer_detail['opening_balance']:,.2f}    期末余额: ¥{customer_detail['closing_balance']:,.2f}"
            ws_detail.cell(row=3, column=1, value=balance_info).font = self.data_font

            # 表头
            detail_headers = [
                "日期",
                "类型",
                "单据编号",
                "摘要",
                "借方金额",
                "贷方金额",
                "余额",
                "备注",
            ]
            for i, header in enumerate(detail_headers, 1):
                cell = ws_detail.cell(row=5, column=i, value=header)
                self._apply_header_style(cell)

            # 明细数据
            ledger_entries = customer_detail["ledger_entries"]
            for idx, entry in enumerate(ledger_entries, 1):
                row_data = [
                    entry["date"],
                    entry["type"],
                    entry["document_no"],
                    entry["description"],
                    entry["debit_amount"],
                    entry["credit_amount"],
                    entry["balance"],
                    entry.get("remark", ""),
                ]

                for i, value in enumerate(row_data, 1):
                    cell = ws_detail.cell(row=idx + 5, column=i, value=value)
                    self._apply_data_style(cell)

                    # 数值格式
                    if i in [5, 6, 7]:  # 金额列
                        cell.number_format = "¥#,##0.00"
                        cell.alignment = self.right_alignment

        # 保存到字节流
        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        excel_buffer.seek(0)

        return excel_buffer.getvalue()

    def export_inventory_excel(self, inventory_data: Dict[str, Any]) -> bytes:
        """导出库存Excel"""
        wb = Workbook()

        # 库存列表表
        ws_inventory = wb.active
        ws_inventory.title = "库存列表"

        # 设置列宽
        inventory_widths = {
            "A": 8,
            "B": 20,
            "C": 15,
            "D": 20,
            "E": 12,
            "F": 12,
            "G": 15,
            "H": 15,
            "I": 15,
            "J": 15,
            "K": 20,
        }
        for col, width in inventory_widths.items():
            ws_inventory.column_dimensions[col].width = width

        # 标题
        ws_inventory.merge_cells("A1:K1")
        title_cell = ws_inventory["A1"]
        title_cell.value = "库 存 列 表"
        title_cell.font = Font(name="微软雅黑", size=16, bold=True)
        title_cell.alignment = self.center_alignment

        # 统计信息
        stats = inventory_data.get("statistics", {})
        stats_row = 3
        ws_inventory.cell(
            row=stats_row, column=1, value=f"总产品数: {stats.get('total_products', 0)}"
        )
        ws_inventory.cell(
            row=stats_row,
            column=3,
            value=f"低库存产品: {stats.get('low_stock_products', 0)}",
        )
        ws_inventory.cell(
            row=stats_row,
            column=5,
            value=f"超库存产品: {stats.get('overstock_products', 0)}",
        )
        ws_inventory.cell(
            row=stats_row,
            column=7,
            value=f"库存总值: ¥{stats.get('total_stock_value', 0):,.2f}",
        )

        # 表头
        inventory_headers = [
            "序号",
            "产品名称",
            "产品分类",
            "规格型号",
            "单位",
            "当前库存",
            "最小库存",
            "最大库存",
            "库存状态",
            "存放位置",
            "最后更新",
        ]

        for i, header in enumerate(inventory_headers, 1):
            cell = ws_inventory.cell(row=5, column=i, value=header)
            self._apply_header_style(cell)

        # 数据行
        inventory_list = inventory_data.get("data", [])
        for idx, inventory in enumerate(inventory_list, 1):
            product = inventory.product

            # 确定库存状态
            if inventory.is_low_stock:
                stock_status = "低库存"
                status_color = "FF0000"  # 红色
            elif inventory.is_overstock:
                stock_status = "超库存"
                status_color = "FFA500"  # 橙色
            else:
                stock_status = "正常"
                status_color = "008000"  # 绿色

            row_data = [
                idx,
                product.name,
                product.category or "",
                product.specification or "",
                product.unit,
                float(inventory.quantity),
                float(inventory.min_quantity) if inventory.min_quantity else "",
                float(inventory.max_quantity) if inventory.max_quantity else "",
                stock_status,
                inventory.location or "",
                inventory.last_updated.date() if inventory.last_updated else "",
            ]

            for i, value in enumerate(row_data, 1):
                cell = ws_inventory.cell(row=idx + 5, column=i, value=value)
                self._apply_data_style(cell)

                # 库存状态颜色
                if i == 9 and stock_status != "正常":
                    cell.font = Font(
                        name="微软雅黑", size=10, color=status_color, bold=True
                    )

                # 数值格式
                if i in [6, 7, 8]:  # 库存数量列
                    cell.number_format = "#,##0.00"
                    cell.alignment = self.right_alignment

        # 低库存预警表
        if inventory_data.get("low_stock_items"):
            ws_low_stock = wb.create_sheet("低库存预警")

            # 设置列宽
            low_stock_widths = {
                "A": 8,
                "B": 20,
                "C": 15,
                "D": 20,
                "E": 12,
                "F": 12,
                "G": 15,
                "H": 15,
                "I": 15,
            }
            for col, width in low_stock_widths.items():
                ws_low_stock.column_dimensions[col].width = width

            # 标题
            ws_low_stock.merge_cells("A1:I1")
            low_stock_title = ws_low_stock["A1"]
            low_stock_title.value = "低 库 存 预 警 列 表"
            low_stock_title.font = Font(
                name="微软雅黑", size=16, bold=True, color="FF0000"
            )
            low_stock_title.alignment = self.center_alignment

            # 表头
            low_stock_headers = [
                "序号",
                "产品名称",
                "产品分类",
                "规格型号",
                "单位",
                "当前库存",
                "最小库存",
                "缺货数量",
                "紧急程度",
            ]

            for i, header in enumerate(low_stock_headers, 1):
                cell = ws_low_stock.cell(row=3, column=i, value=header)
                self._apply_header_style(cell)

            # 低库存数据
            for idx, inventory in enumerate(inventory_data["low_stock_items"], 1):
                product = inventory.product
                shortage_quantity = float(
                    (inventory.min_quantity or 0) - inventory.quantity
                )

                # 确定紧急程度
                if shortage_quantity >= (float(inventory.min_quantity or 0) * 0.5):
                    urgency = "紧急"
                    urgency_color = "FF0000"  # 红色
                elif shortage_quantity >= (float(inventory.min_quantity or 0) * 0.2):
                    urgency = "较急"
                    urgency_color = "FFA500"  # 橙色
                else:
                    urgency = "一般"
                    urgency_color = "008000"  # 绿色

                row_data = [
                    idx,
                    product.name,
                    product.category or "",
                    product.specification or "",
                    product.unit,
                    float(inventory.quantity),
                    float(inventory.min_quantity) if inventory.min_quantity else "",
                    shortage_quantity,
                    urgency,
                ]

                for i, value in enumerate(row_data, 1):
                    cell = ws_low_stock.cell(row=idx + 3, column=i, value=value)
                    self._apply_data_style(cell)

                    # 紧急程度颜色
                    if i == 9:
                        cell.font = Font(
                            name="微软雅黑", size=10, color=urgency_color, bold=True
                        )

                    # 数值格式
                    if i in [6, 7, 8]:  # 库存数量列
                        cell.number_format = "#,##0.00"
                        cell.alignment = self.right_alignment

        # 保存到字节流
        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        excel_buffer.seek(0)

        return excel_buffer.getvalue()

    def create_workbook_from_dataframe(
        self, df: pd.DataFrame, sheet_name: str = "Sheet1"
    ) -> bytes:
        """从DataFrame创建Excel文件"""
        wb = Workbook()
        ws = wb.active
        ws.title = sheet_name

        # 将DataFrame写入工作表
        for r in dataframe_to_rows(df, index=False, header=True):
            ws.append(r)

        # 应用样式
        # 表头样式
        for cell in ws[1]:
            self._apply_header_style(cell)

        # 数据样式
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                self._apply_data_style(cell)

        # 自动调整列宽
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

        # 保存到字节流
        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        excel_buffer.seek(0)

        return excel_buffer.getvalue()

    def export_custom_data(
        self,
        data: List[Dict[str, Any]],
        headers: Dict[str, str],
        title: str = "导出数据",
        filename: str = "export.xlsx",
    ) -> bytes:
        """导出自定义数据"""
        wb = Workbook()
        ws = wb.active
        ws.title = title[:31]  # Excel工作表名称最大长度31

        # 设置列宽
        for i in range(1, len(headers) + 1):
            ws.column_dimensions[chr(64 + i)].width = 15

        # 标题
        ws.merge_cells(f"A1:{chr(64 + len(headers))}1")
        title_cell = ws["A1"]
        title_cell.value = title
        title_cell.font = Font(name="微软雅黑", size=14, bold=True)
        title_cell.alignment = self.center_alignment

        # 表头
        header_keys = list(headers.keys())
        header_labels = list(headers.values())

        for i, header in enumerate(header_labels, 1):
            cell = ws.cell(row=3, column=i, value=header)
            self._apply_header_style(cell)

        # 数据行
        for row_idx, row_data in enumerate(data, 1):
            for col_idx, key in enumerate(header_keys, 1):
                value = row_data.get(key, "")
                cell = ws.cell(row=row_idx + 3, column=col_idx, value=value)
                self._apply_data_style(cell)

        # 保存到字节流
        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        excel_buffer.seek(0)

        return excel_buffer.getvalue()


# 创建服务工厂函数
def get_excel_service() -> ExcelService:
    """获取Excel服务实例"""
    return ExcelService()
