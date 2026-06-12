#!/usr/bin/env python3
"""纳指100盯盘日报 -> WxPusher 微信推送。基准 NDX，对应南方纳指100 QDII(02100)。
token/UID 从环境变量读取（GitHub Secrets），不写死在代码里。"""
import os
import yfinance as yf
import requests

APPTOKEN = os.environ["WXPUSHER_APPTOKEN"]
UID = os.environ["WXPUSHER_UID"]

def build():
    h = yf.Ticker("^NDX").history(period="2y")
    c, o, hi, lo, v = h["Close"], h["Open"], h["High"], h["Low"], h["Volume"]
    last, prev = c.iloc[-1], c.iloc[-2]
    chg = last - prev; pct = chg / prev * 100
    ma5, ma20 = c.tail(5).mean(), c.tail(20).mean()
    ma120, ma250 = c.tail(120).mean(), c.tail(250).mean()
    dev250 = (last - ma250) / ma250 * 100
    yr_hi = c.tail(250).max(); dd = (last - yr_hi) / yr_hi * 100
    day_hi, day_lo, day_open = hi.iloc[-1], lo.iloc[-1], o.iloc[-1]
    amp = (day_hi - day_lo) / prev * 100
    d = c.index[-1].date()
    pos = lambda p, m: "站上" if p >= m else "跌破"
    above = sum(last >= m for m in (ma5, ma20, ma120, ma250))
    if last > ma20 > ma120 > ma250: trend = "多头排列，中长期趋势向上"
    elif last < ma20 < ma120 < ma250: trend = "空头排列，中长期趋势向下"
    else: trend = f"均线交错（现价站上 {above}/4 条均线）"
    if dd <= -25 or dev250 <= -15: sig, act, amt, clr = "极度低估", "大力加仓", "2n (2000)", "#c0392b"
    elif dev250 <= -5: sig, act, amt, clr = "低估", "加仓", "1.5n (1500)", "#e67e22"
    elif dev250 < 15: sig, act, amt, clr = "正常", "维持", "1n (1000)", "#27ae60"
    elif dev250 < 25: sig, act, amt, clr = "偏高", "减额", "0.5n (500)", "#e67e22"
    else: sig, act, amt, clr = "极度高估", "暂停", "0n（攒子弹）", "#c0392b"
    pc = "#c0392b" if chg >= 0 else "#27ae60"
    html = f"""<div style="font-family:sans-serif;font-size:15px;line-height:1.7">
<div style="background:#1a1a2e;color:#fff;padding:12px;border-radius:8px;margin-bottom:10px">
<b style="font-size:17px">纳指100 盯盘日报</b><br>
<span style="font-size:12px;opacity:.85">{d} · 南方纳指100 QDII(02100) · 基准 NDX</span></div>
<b>① 行情快照</b><br>
收盘 <b style="font-size:18px">{last:,.2f}</b> <span style="color:{pc}">{chg:+.2f} ({pct:+.2f}%)</span><br>
开盘 {day_open:,.2f} ｜ 昨收 {prev:,.2f}<br>
最高/最低 {day_hi:,.2f} / {day_lo:,.2f}<br>
振幅 {amp:.2f}% ｜ 量 {v.iloc[-1]/1e8:.1f} 亿<br><br>
<b>② 趋势 / 技术面</b><br>
MA5 {ma5:,.0f}（{pos(last,ma5)}）｜ MA20 {ma20:,.0f}（{pos(last,ma20)}）<br>
MA120 {ma120:,.0f}（{pos(last,ma120)}）｜ MA250 {ma250:,.0f}（{pos(last,ma250)}）<br>
👉 {trend}<br><br>
<b>③ 估值 / 位置</b><br>
年线乖离率 <b>{dev250:+.2f}%</b><br>
近一年高点 {yr_hi:,.2f} ｜ 当前回撤 {dd:+.2f}%<br>
<span style="color:#999;font-size:12px">(估值PE分位：第二阶段接入)</span><br><br>
<div style="background:{clr};color:#fff;padding:10px;border-radius:8px">
<b>④ 定投建议：{sig}</b><br>
动作：{act} ｜ 本期金额：<b>{amt}</b><br>
<span style="font-size:13px">乖离年线 {dev250:+.1f}%，按规则{act}，省下的攒子弹等回调</span></div><br>
<b>⑤ 风险提示</b><br>
<span style="font-size:13px;color:#666">· 数据基于 NDX 指数，基金净值受美元/人民币汇率影响，涨跌可能不同步<br>
· 留意美联储议息 / 财报季 / 美股假期(净值不更新)</span><br><br>
<span style="font-size:12px;color:#999">规则化决策辅助，非买卖指令。阈值可调，最终由你决定。</span></div>"""
    return html, f"纳指日报 {pct:+.1f}% [{sig}·{act}]"

def send(html, summary):
    r = requests.post("https://wxpusher.zjiecode.com/api/send/message", json={
        "appToken": APPTOKEN, "content": html, "summary": summary,
        "contentType": 2, "uids": [UID],
    }, timeout=30)
    print("HTTP", r.status_code, r.text)

if __name__ == "__main__":
    html, summary = build()
    send(html, summary)
