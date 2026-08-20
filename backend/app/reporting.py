from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = colors.HexColor("#0B1428")
NAVY_2 = colors.HexColor("#111E38")
BLUE = colors.HexColor("#6E86FF")
BLUE_LIGHT = colors.HexColor("#DDE5FF")
TEXT = colors.HexColor("#17233D")
MUTED = colors.HexColor("#66738D")
LINE = colors.HexColor("#D9E0EC")
SOFT = colors.HexColor("#F4F7FC")
WHITE = colors.white
GREEN = colors.HexColor("#1B8A68")
AMBER = colors.HexColor("#B27616")
RED = colors.HexColor("#B33D53")
PURPLE = colors.HexColor("#7658B8")

RISK_LABELS = {"CRITICAL": "Crítico", "VERY_HIGH": "Muito alto", "HIGH": "Alto", "MODERATE": "Moderado", "MEDIUM": "Médio", "LOW": "Baixo"}
STATUS_LABELS = {"NEW": "Novo", "REVIEWED": "Revisado", "REMOVAL_AVAILABLE": "Remoção disponível", "REMOVAL_REQUESTED": "Remoção solicitada", "REMOVED": "Removido", "NOT_REMOVABLE": "Não removível", "FALSE_POSITIVE": "Falso positivo", "PERSISTENT": "Persistente", "COMPLETED": "Concluída", "COMPLETED_WITH_WARNINGS": "Concluída com avisos", "RUNNING": "Em execução"}
RISK_COLORS = {"CRITICAL": RED, "VERY_HIGH": RED, "HIGH": colors.HexColor("#D86D32"), "MODERATE": AMBER, "MEDIUM": AMBER, "LOW": GREEN}


def _text(value) -> str:
    return escape("" if value is None else str(value))


def _dt(value) -> str:
    if not value:
        return "—"
    return value.strftime("%d/%m/%Y %H:%M") if hasattr(value, "strftime") else str(value)


def _date(value) -> str:
    if not value:
        return "—"
    return value.strftime("%d/%m/%Y") if hasattr(value, "strftime") else str(value)


def _short_url(value: str | None, limit: int = 76) -> str:
    if not value:
        return "—"
    value = str(value)
    return value if len(value) <= limit else value[: limit - 1] + "…"


def _risk_label(value: str | None) -> str:
    return RISK_LABELS.get((value or "LOW").upper(), value or "Baixo")


def _status_label(value: str | None) -> str:
    return STATUS_LABELS.get((value or "").upper(), value or "—")


def _score_band(score: int) -> tuple[str, colors.Color]:
    if score >= 80:
        return "Atenção imediata", RED
    if score >= 55:
        return "Atenção elevada", AMBER
    if score >= 25:
        return "Acompanhamento recomendado", BLUE
    return "Cenário controlado", GREEN


def _styles():
    base = getSampleStyleSheet()
    return {
        "cover_kicker": ParagraphStyle("cover_kicker", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=BLUE_LIGHT, tracking=1.5, spaceAfter=10),
        "cover_title": ParagraphStyle("cover_title", parent=base["Title"], fontName="Helvetica-Bold", fontSize=27, leading=31, textColor=WHITE, alignment=TA_LEFT, spaceAfter=10),
        "cover_subtitle": ParagraphStyle("cover_subtitle", parent=base["Normal"], fontName="Helvetica", fontSize=11, leading=16, textColor=colors.HexColor("#BFCBEB"), spaceAfter=18),
        "section": ParagraphStyle("section", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=TEXT, spaceBefore=8, spaceAfter=5),
        "section_intro": ParagraphStyle("section_intro", parent=base["Normal"], fontName="Helvetica", fontSize=9.5, leading=14, textColor=MUTED, spaceAfter=13),
        "subsection": ParagraphStyle("subsection", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=TEXT, spaceBefore=8, spaceAfter=7),
        "body": ParagraphStyle("body", parent=base["BodyText"], fontName="Helvetica", fontSize=9.2, leading=14, textColor=TEXT, spaceAfter=7),
        "small": ParagraphStyle("small", parent=base["BodyText"], fontName="Helvetica", fontSize=7.4, leading=10, textColor=MUTED),
        "tiny": ParagraphStyle("tiny", parent=base["BodyText"], fontName="Helvetica", fontSize=6.8, leading=8.5, textColor=MUTED),
        "card_label": ParagraphStyle("card_label", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=7.3, leading=9, textColor=MUTED, uppercase=True),
        "card_value": ParagraphStyle("card_value", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=19, leading=22, textColor=TEXT),
        "table_head": ParagraphStyle("table_head", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=7.2, leading=9, textColor=WHITE),
        "table_cell": ParagraphStyle("table_cell", parent=base["Normal"], fontName="Helvetica", fontSize=7.1, leading=9, textColor=TEXT),
        "table_cell_bold": ParagraphStyle("table_cell_bold", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=7.1, leading=9, textColor=TEXT),
        "callout": ParagraphStyle("callout", parent=base["Normal"], fontName="Helvetica", fontSize=9, leading=14, textColor=TEXT),
        "footer": ParagraphStyle("footer", parent=base["Normal"], fontName="Helvetica", fontSize=7, leading=9, textColor=colors.HexColor("#8A96A9")),
        "center_small": ParagraphStyle("center_small", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=7.5, leading=10, textColor=MUTED, alignment=TA_CENTER),
    }


def _p(value, style):
    return Paragraph(_text(value), style)


def _rich(value, style):
    return Paragraph(str(value), style)


def _card(label: str, value: str, detail: str, styles, accent=BLUE):
    body = [_p(label.upper(), styles["card_label"]), Spacer(1, 4), _p(value, styles["card_value"]), Spacer(1, 3), _p(detail, styles["small"])]
    table = Table([[body]], colWidths=[43 * mm], rowHeights=[27 * mm])
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), SOFT), ("BOX", (0, 0), (-1, -1), 0.6, LINE), ("LINEBEFORE", (0, 0), (0, -1), 3, accent), ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return table


def _tag(text: str, color=BLUE):
    t = Table([[_p(text, ParagraphStyle("tag", fontName="Helvetica-Bold", fontSize=7.2, leading=9, textColor=color, alignment=TA_CENTER))]], colWidths=[27 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.Color(color.red, color.green, color.blue, alpha=0.12)), ("BOX", (0, 0), (-1, -1), 0.4, colors.Color(color.red, color.green, color.blue, alpha=0.35)), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def _header_footer(canvas, doc):
    canvas.saveState()
    width, height = A4
    if doc.page > 1:
        canvas.setFillColor(NAVY)
        canvas.rect(0, height - 12 * mm, width, 12 * mm, fill=1, stroke=0)
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(WHITE)
        canvas.drawString(16 * mm, height - 7.8 * mm, "ZEUS PRIVACY")
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#C6D1F5"))
        canvas.drawRightString(width - 16 * mm, height - 7.8 * mm, "RELATÓRIO DE INTELIGÊNCIA DE PRIVACIDADE")
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(16 * mm, 13 * mm, width - 16 * mm, 13 * mm)
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(colors.HexColor("#8A96A9"))
    canvas.drawString(16 * mm, 8 * mm, "Uso restrito · Dados provenientes exclusivamente do ambiente local ZEUS")
    canvas.drawRightString(width - 16 * mm, 8 * mm, f"Página {doc.page}")
    canvas.restoreState()


def _risk_table(findings, styles):
    counts = Counter((f.risk or "LOW").upper() for f in findings)
    order = ["CRITICAL", "VERY_HIGH", "HIGH", "MEDIUM", "MODERATE", "LOW"]
    rows = [[_p("NÍVEL", styles["table_head"]), _p("ACHADOS", styles["table_head"]), _p("PARTICIPAÇÃO", styles["table_head"]), _p("LEITURA", styles["table_head"])]]
    total = len(findings) or 1
    interpretations = {"CRITICAL": "Ação prioritária", "VERY_HIGH": "Ação prioritária", "HIGH": "Revisão prioritária", "MEDIUM": "Revisão recomendada", "MODERATE": "Acompanhamento", "LOW": "Baixa prioridade"}
    for risk in order:
        count = counts.get(risk, 0)
        if not count and risk in {"VERY_HIGH", "MODERATE"}:
            continue
        rows.append([_p(_risk_label(risk), styles["table_cell_bold"]), _p(str(count), styles["table_cell"]), _p(f"{count / total:.0%}", styles["table_cell"]), _p(interpretations[risk], styles["table_cell"])])
    table = Table(rows, colWidths=[42 * mm, 24 * mm, 30 * mm, 66 * mm], repeatRows=1)
    commands = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), 0.35, LINE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, SOFT]), ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]
    for index, risk in enumerate([r for r in order if counts.get(r, 0) or r not in {"VERY_HIGH", "MODERATE"}], start=1):
        commands.append(("LINEBEFORE", (0, index), (0, index), 3, RISK_COLORS.get(risk, BLUE)))
    table.setStyle(TableStyle(commands))
    return table


def _distribution_table(title: str, values: Counter, styles):
    rows = [[_p(title.upper(), styles["table_head"]), _p("QUANTIDADE", styles["table_head"])]]
    for label, count in values.most_common():
        rows.append([_p(label, styles["table_cell"]), _p(str(count), styles["table_cell_bold"])])
    if len(rows) == 1:
        rows.append([_p("Nenhum registro", styles["table_cell"]), _p("0", styles["table_cell"])])
    table = Table(rows, colWidths=[54 * mm, 30 * mm], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), 0.35, LINE), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, SOFT]), ("ALIGN", (1, 1), (1, -1), "RIGHT"), ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return table


def build_privacy_report(path: Path, client, identities, findings, scans, cases, removals, evidence_counts, score: int, explanation: str, attack_surface: dict):
    styles = _styles()
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=16 * mm, leftMargin=16 * mm, topMargin=20 * mm, bottomMargin=19 * mm, title="ZEUS Privacy — Relatório de Inteligência", author="ZEUS Privacy")
    story = []
    active_findings = [f for f in findings if f.status not in {"REMOVED", "FALSE_POSITIVE", "ARCHIVED"}]
    high_findings = [f for f in active_findings if (f.risk or "").upper() in {"CRITICAL", "VERY_HIGH", "HIGH"}]
    band, band_color = _score_band(score)
    generated = datetime.now()

    cover = Table([[[_p("ZEUS PRIVACY INTELLIGENCE", styles["cover_kicker"]), _p("Relatório de Inteligência\nde Privacidade", styles["cover_title"]), _p("Uma visão executiva, técnica e rastreável da presença digital observada para este titular.", styles["cover_subtitle"]), Spacer(1, 9), _p(f"CLIENTE  ·  {client.name}", styles["small"]), _p(f"GERADO EM  ·  {_dt(generated)}", styles["small"]), _p("ESCOPO  ·  Dados locais, fontes consultadas e registros persistidos", styles["small"])]]], colWidths=[178 * mm], rowHeights=[92 * mm])
    cover.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("BOX", (0, 0), (-1, -1), 0, NAVY), ("LEFTPADDING", (0, 0), (-1, -1), 16), ("RIGHTPADDING", (0, 0), (-1, -1), 16), ("TOPPADDING", (0, 0), (-1, -1), 15), ("BOTTOMPADDING", (0, 0), (-1, -1), 12)]))
    story.extend([Spacer(1, 10 * mm), cover, Spacer(1, 9 * mm)])
    score_panel = Table([[[_p("PRIVACY SCORE", styles["card_label"]), _p(f"{score}/100", ParagraphStyle("score", fontName="Helvetica-Bold", fontSize=24, leading=26, textColor=WHITE)), _p(band.upper(), ParagraphStyle("band", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=BLUE_LIGHT))], [_p("INTERPRETAÇÃO", styles["card_label"]), _p(explanation or "Nenhum fator de risco ativo.", ParagraphStyle("score_desc", fontName="Helvetica", fontSize=9, leading=13, textColor=colors.HexColor("#D3DCF7")))]]], colWidths=[43 * mm, 52 * mm, 83 * mm])
    score_panel.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY_2), ("LINEBEFORE", (0, 0), (0, -1), 4, band_color), ("SPAN", (1, 1), (2, 1)), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    story.append(score_panel)
    story.append(Spacer(1, 8 * mm))
    story.append(_p("Este relatório foi produzido a partir dos registros locais do ZEUS Privacy. Um resultado só é considerado exposição quando retornado pela fonte consultada e persistido no banco; fontes manuais, bloqueios e solicitações de autenticação permanecem explicitamente sinalizados.", styles["small"]))
    story.append(PageBreak())

    story.extend([_p("Resumo executivo", styles["section"]), _p("Esta seção concentra os indicadores que orientam a decisão do operador. Os números abaixo representam o estado registrado no momento da geração e podem mudar após uma nova auditoria, revisão ou confirmação de remoção.", styles["section_intro"])])
    metrics = [
        _card("Identificadores", str(len(identities)), "registros autorizados", styles, BLUE),
        _card("Achados ativos", str(len(active_findings)), "sem removidos ou falsos positivos", styles, RED if active_findings else GREEN),
        _card("Risco alto", str(len(high_findings)), "críticos, muito altos ou altos", styles, RED if high_findings else GREEN),
        _card("Fontes / ciclos", f"{len({f.source_id for f in findings if f.source_id})} / {len(scans)}", "fontes com achados · auditorias", styles, PURPLE),
    ]
    metric_table = Table([metrics], colWidths=[44 * mm] * 4)
    metric_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
    story.extend([metric_table, Spacer(1, 8 * mm)])
    actions = []
    if high_findings:
        actions.append(f"Revisar {len(high_findings)} achado(s) de risco elevado antes de solicitar qualquer remoção.")
    if any(f.status == "NEW" for f in active_findings):
        actions.append("Classificar os achados novos e anexar evidências locais quando necessário.")
    if any(f.status == "REMOVAL_REQUESTED" for f in findings):
        actions.append("Acompanhar as solicitações de remoção já registradas e confirmar o resultado externamente.")
    if not actions:
        actions.append("Nenhuma ação prioritária foi inferida; mantenha o monitoramento periódico e revise fontes manuais quando aplicável.")
    story.extend([_p("Leitura operacional", styles["subsection"]), _p(" ".join(actions), styles["body"]), _p("Limite de interpretação", styles["subsection"]), _p("O Privacy Score é um indicador determinístico do motor local e não substitui análise jurídica, confirmação do titular ou verificação manual da página original. A remoção de um resultado não garante a remoção de cópias, caches ou republicações.", styles["body"]), PageBreak()])

    story.extend([_p("Mapa de risco e superfície de exposição", styles["section"]), _p("A distribuição abaixo combina risco, status e categoria dos achados efetivamente registrados. Itens removidos ou classificados como falso positivo não entram no cálculo de risco ativo.", styles["section_intro"])])
    left = _risk_table(findings, styles)
    status_counts = Counter(_status_label(f.status) for f in findings)
    surface_counts = Counter({key: value for key, value in (attack_surface or {}).items() if value})
    right = Table([[_distribution_table("Status", status_counts, styles)], [Spacer(1, 5)], [_distribution_table("Superfície", surface_counts, styles)]], colWidths=[87 * mm])
    right.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    overview = Table([[left, right]], colWidths=[92 * mm, 84 * mm])
    overview.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 5)]))
    story.extend([overview, Spacer(1, 8 * mm), _p("Interpretação", styles["subsection"]), _p(f"O cenário atual contém {len(active_findings)} achado(s) ativo(s), dos quais {len(high_findings)} estão classificados como alto risco ou superior. A superfície calculada pelo motor indica onde a exposição está concentrada; ela não presume que uma conta ou perfil exista sem um achado persistido.", styles["body"]), PageBreak()])

    story.extend([_p("Identidades e fontes observadas", styles["section"]), _p("Identificadores são exibidos para permitir conferência do escopo autorizado. Fontes sem conector automático continuam documentadas, mas não são tratadas como consultadas apenas por estarem no catálogo.", styles["section_intro"])])
    identity_rows = [[_p("TIPO", styles["table_head"]), _p("VALOR", styles["table_head"]), _p("ORIGEM", styles["table_head"]), _p("CONFIANÇA", styles["table_head"]), _p("CADASTRO", styles["table_head"])]]
    for identity in identities:
        identity_rows.append([_p(identity.kind, styles["table_cell_bold"]), _p(identity.value, styles["table_cell"]), _p(identity.source or "OPERATOR", styles["table_cell"]), _p(f"{(identity.confidence if identity.confidence is not None else 1):.0%}", styles["table_cell"]), _p(_date(identity.created_at), styles["table_cell"])])
    if len(identity_rows) == 1:
        identity_rows.append([_p("Nenhum identificador cadastrado", styles["table_cell"]), "", "", "", ""])
    identity_table = Table(identity_rows, colWidths=[27 * mm, 68 * mm, 30 * mm, 25 * mm, 27 * mm], repeatRows=1)
    identity_table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), 0.35, LINE), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, SOFT]), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story.extend([identity_table, Spacer(1, 8 * mm)])
    source_counts = Counter((f.source.name if f.source else "Fonte local") for f in findings)
    source_rows = [[_p("FONTE", styles["table_head"]), _p("ACHADOS", styles["table_head"]), _p("DOMÍNIO / OBSERVAÇÃO", styles["table_head"])]]
    source_by_name = {}
    for finding in findings:
        if finding.source:
            source_by_name[finding.source.name] = finding.source
    for name, count in source_counts.most_common():
        source = source_by_name.get(name)
        source_rows.append([_p(name, styles["table_cell_bold"]), _p(str(count), styles["table_cell"]), _p(source.domain if source else "Registro local", styles["table_cell"])])
    if len(source_rows) == 1:
        source_rows.append([_p("Nenhuma fonte com achado registrado", styles["table_cell"]), "0", "—"])
    source_table = Table(source_rows, colWidths=[65 * mm, 25 * mm, 87 * mm], repeatRows=1)
    source_table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), 0.35, LINE), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, SOFT]), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story.extend([_p("Fontes com resultados", styles["subsection"]), source_table, PageBreak()])

    story.extend([_p("Registro detalhado de achados", styles["section"]), _p("Cada registro abaixo mantém a relação entre identificador, fonte, URL observada, classificação, confiança e status operacional. URLs longas são abreviadas apenas visualmente; o valor original permanece no banco e nas exportações.", styles["section_intro"])])
    finding_rows = [[_p("ID / RISCO", styles["table_head"]), _p("FONTE / IDENTIFICADOR", styles["table_head"]), _p("ACHADO / URL", styles["table_head"]), _p("STATUS", styles["table_head"]), _p("CONF.", styles["table_head"])]]
    for finding in sorted(findings, key=lambda item: ((item.risk or "LOW"), item.last_checked_at or datetime.min), reverse=True):
        source_name = finding.source.name if finding.source else "Fonte local"
        title = finding.title or "Sem título"
        url = _short_url(finding.url)
        finding_rows.append([_rich(f"#{_text(finding.id)}<br/>{_text(_risk_label(finding.risk))}", styles["table_cell_bold"]), _rich(f"{_text(source_name)}<br/><font color='#66738D'>{_text(finding.related_identifier or '—')}</font>", styles["table_cell"]), _rich(f"{_text(title)}<br/><font color='#66738D'>{_text(url)}</font>", styles["table_cell"]), _p(_status_label(finding.status), styles["table_cell"]), _p(f"{finding.confidence:.0%}", styles["table_cell"])])
    if len(finding_rows) == 1:
        finding_rows.append([_p("—", styles["table_cell"]), _p("Nenhum achado registrado", styles["table_cell"]), _p("—", styles["table_cell"]), _p("—", styles["table_cell"]), _p("—", styles["table_cell"])])
    finding_table = Table(finding_rows, colWidths=[24 * mm, 45 * mm, 67 * mm, 27 * mm, 15 * mm], repeatRows=1)
    commands = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), 0.35, LINE), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, SOFT]), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]
    for row_index, finding in enumerate(findings, start=1):
        commands.append(("LINEBEFORE", (0, row_index), (0, row_index), 2, RISK_COLORS.get((finding.risk or "LOW").upper(), BLUE)))
    finding_table.setStyle(TableStyle(commands))
    story.append(finding_table)
    story.append(PageBreak())

    story.extend([_p("Auditorias, evidências e próximos passos", styles["section"]), _p("A última seção documenta a cadeia operacional: quando as auditorias ocorreram, quantos identificadores foram utilizados, quais resultados foram persistidos e quais ações dependem do operador.", styles["section_intro"])])
    scan_rows = [[_p("AUDITORIA", styles["table_head"]), _p("STATUS", styles["table_head"]), _p("IDENTIFICADORES", styles["table_head"]), _p("ACHADOS", styles["table_head"]), _p("INÍCIO", styles["table_head"]), _p("CONCLUSÃO", styles["table_head"])]]
    for scan in scans:
        scan_rows.append([_p(f"AUD-{scan.id:04d}", styles["table_cell_bold"]), _p(_status_label(scan.status), styles["table_cell"]), _p(str(scan.identifiers_count), styles["table_cell"]), _p(str(scan.findings_count), styles["table_cell"]), _p(_dt(scan.started_at), styles["table_cell"]), _p(_dt(scan.completed_at), styles["table_cell"])])
    if len(scan_rows) == 1:
        scan_rows.append([_p("Nenhuma auditoria registrada", styles["table_cell"]), "", "", "", "", ""])
    scan_table = Table(scan_rows, colWidths=[26 * mm, 35 * mm, 26 * mm, 20 * mm, 34 * mm, 34 * mm], repeatRows=1)
    scan_table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), 0.35, LINE), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, SOFT]), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story.extend([_p("Histórico de auditorias", styles["subsection"]), scan_table, Spacer(1, 7 * mm)])
    evidence_total = sum(evidence_counts.values())
    removal_pending = sum(1 for item in removals if item.status in {"PENDING", "IN_PROGRESS", "MANUAL_REQUIRED"})
    story.extend([_p("Estado documental", styles["subsection"]), _p(f"Foram registrados {evidence_total} item(ns) de evidência local associados aos achados e {removal_pending} solicitação(ões) de remoção ainda pendente(s) ou dependente(s) de ação manual. A ausência de evidência não significa que o achado seja falso; significa que o operador ainda não anexou uma captura ou snapshot local.", styles["body"])])
    action_rows = [[_p("PRIORIDADE", styles["table_head"]), _p("AÇÃO RECOMENDADA", styles["table_head"]), _p("RESPONSÁVEL", styles["table_head"])]]
    if high_findings:
        action_rows.append([_tag("ALTA", RED), _p("Revisar e confirmar os achados de risco alto ou superior; preservar evidência antes de qualquer solicitação externa.", styles["table_cell"]), _p("Operador local", styles["table_cell"])])
    if any(f.status == "NEW" for f in active_findings):
        action_rows.append([_tag("MÉDIA", AMBER), _p("Classificar achados novos, registrar notas e decidir se há base para solicitar remoção oficial.", styles["table_cell"]), _p("Operador local", styles["table_cell"])])
    action_rows.append([_tag("CONTÍNUA", BLUE), _p("Executar novo ciclo de monitoramento em intervalo definido e comparar itens novos, persistentes e removidos.", styles["table_cell"]), _p("Operador local", styles["table_cell"])])
    action_table = Table(action_rows, colWidths=[31 * mm, 112 * mm, 32 * mm], repeatRows=1)
    action_table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), 0.35, LINE), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, SOFT]), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    story.extend([_p("Plano de ação", styles["subsection"]), action_table, Spacer(1, 8 * mm), HRFlowable(width="100%", thickness=0.6, color=LINE), Spacer(1, 5 * mm), _p("Metodologia e limites", styles["subsection"]), _p("O ZEUS Privacy funciona em modo local-first. Este documento não contém senhas, tokens, cookies, dumps ou credenciais. Fontes que exigem login, CAPTCHA, 2FA, verificação de identidade ou confirmação humana permanecem sob controle do operador. O relatório descreve observações técnicas, não confirma por si só a titularidade de uma conta nem garante a remoção de conteúdo de terceiros.", styles["body"])])
    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
