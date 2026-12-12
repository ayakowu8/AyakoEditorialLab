#!/usr/bin/env python3
"""Local, advisory checks for editorial drafts; no network, credentials or AI."""
import argparse
import json
import re
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

class Inspector(HTMLParser):
    def __init__(self):
        super().__init__(); self.images=[]; self.links=[]; self.text=[]
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag=='img': self.images.append(attrs.get('src',''))
        if tag=='a': self.links.append(attrs.get('href',''))
    def handle_data(self, data): self.text.append(data)

def inspect(path):
    raw=path.read_text(encoding='utf-8'); html_mode=path.suffix.lower() in ('.html','.htm')
    parser=Inspector(); parser.feed(raw if html_mode else '')
    content=unescape(' '.join(parser.text)) if html_mode else raw
    urls=re.findall(r'https?://[^\s<>\)\]"\']+',raw)
    warnings=[]
    if not urls: warnings.append('未找到来源网址；请人工检查是否应补充原始资料。')
    placeholders=re.findall(r'\b(?:TODO|TBD)\b|待补充|此处填写|待核实',content,re.I)
    if placeholders: warnings.append('发现可能的占位或待核实标记：'+', '.join(sorted(set(placeholders))))
    paragraphs=[re.sub(r'\s+','',x) for x in re.split(r'\n\s*\n',content) if x.strip()] if not html_mode else []
    long_count=sum(len(p)>220 for p in paragraphs)
    if long_count: warnings.append('发现 %d 个超过 220 字符的段落，建议检查手机阅读体验。'%long_count)
    for src in parser.images:
        if not src: warnings.append('HTML 图片缺少 src。')
        elif not urlsplit(src).scheme and not (path.parent/src).exists(): warnings.append('本地图片路径不存在：'+src)
        elif urlsplit(src).scheme and urlsplit(src).scheme not in ('http','https','data'): warnings.append('图片地址协议需人工检查：'+src)
    return {'file':str(path),'characters':len(re.sub(r'\s+','',content)),'detected_urls':len(set(urls)),'html_images':len(parser.images) if html_mode else None,'warnings':warnings,'scope':'仅机械提示；不验证事实、图片版权、传播效果或微信兼容性。'}

def main():
    ap=argparse.ArgumentParser(description='文章本地基础检查（仅提示，不替代事实核查）')
    ap.add_argument('article',type=Path);ap.add_argument('--json',action='store_true');args=ap.parse_args()
    if not args.article.is_file():ap.error('文章文件不存在')
    result=inspect(args.article)
    if args.json:print(json.dumps(result,ensure_ascii=False,indent=2))
    else:
        print('文章：',result['file'],' | 字符：',result['characters'],' | 链接：',result['detected_urls'])
        print('提示：'+'；'.join(result['warnings']) if result['warnings'] else '基础检查未发现提示。')
        print(result['scope'])
if __name__=='__main__':main()
