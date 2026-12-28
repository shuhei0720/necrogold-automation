"""Generate bounded C numeric constants; no original image is an input."""
import argparse
import hashlib
import json
from pathlib import Path

COVERAGE_SHA='061a3989de2729ea4f327976b8d265f14f6918aaccb42a9cd932356623a3abb4'


def load(path,digest):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('fixed_feature_identity')
    return json.loads(raw)


def icon_arrays(lines,key,icon):
    w,h=icon['width'],icon['height'];bright,dark=icon['bright'],icon['dark']
    if not (1<=w<=36 and 1<=h<=36 and 1<=len(bright)<=1296 and 1<=len(dark)<=1296):raise ValueError('icon_bounds')
    for row in bright:
        if len(row)!=5 or not (0<=row[0]<w and 0<=row[1]<h and all(type(v) is int and 0<=v<=255 for v in row[2:])):raise ValueError('bright_bounds')
    for row in dark:
        if len(row)!=2 or not (0<=row[0]<w and 0<=row[1]<h):raise ValueError('dark_bounds')
    intensities=[sum(p[2:]) for p in bright];total=sum(intensities)
    energy=sum(sum(c*c for c in p[2:]) for p in bright)
    variance=sum(v*v for v in intensities)-total*total/len(bright)
    if (icon['energy'],icon['target_sum'],icon['target_var'])!=(energy,total,variance):raise ValueError('icon_moments')
    if not (0<energy<2**31 and 0<total<2**31 and variance>0):raise ValueError('moment_bounds')
    lines.append('static const R94BankBright '+key+'_bright[] = {'+','.join('{'+','.join(map(str,p))+'}' for p in bright)+'};')
    lines.append('static const R94BankDark '+key+'_dark[] = {'+','.join('{'+','.join(map(str,p))+'}' for p in dark)+'};')
    return '{%d,%d,%d,%d,%s_bright,%s_dark,INT32_C(%d),INT32_C(%d),%s}'%(w,h,len(bright),len(dark),key,key,energy,total,variance.hex())


def word_array(lines,key,word,max_height=12,max_width=96):
    w,h,ink=word['width'],word['height'],word['ink'];rows=[int(row,16) for row in word['rows_hex']]
    if not (1<=w<=max_width and 1<=h<=max_height and len(rows)==h and ink==sum(v.bit_count() for v in rows) and ink>0 and all(0<=v<1<<w for v in rows)):raise ValueError('word_bounds')
    lines.append('static const uint64_t '+key+'[][2] = {'+','.join('{UINT64_C(0x%016x),UINT64_C(0x%016x)}'%(v&((1<<64)-1),v>>64) for v in rows)+'};')
    return w,h,ink


def output(coverage_path):
    auth=load(coverage_path,COVERAGE_SHA)
    if auth['schema']!='ngg2-goldshop-auth-features-v1' or not 1<=len(auth['shop_glyphs'])<=4 or not 1<=len(auth['merchant_icons'])<=2:raise ValueError('auth_schema')
    cover=['/* Generated limited gold-shop authentication features; no original raster. */','#ifndef NG2_RING_COVERAGE_H','#define NG2_RING_COVERAGE_H','#include <stdint.h>',
      'typedef struct { uint8_t dx,dy,r,g,b; } R94BankBright;',
      'typedef struct { uint8_t dx,dy; } R94BankDark;',
      'typedef struct { uint16_t width,height,count,dark_count; const R94BankBright *bright; const R94BankDark *dark; int32_t energy,target_sum; double target_var; } R94BankIcon;',
      '_Static_assert(INT64_C(1296)*765*765<INT32_MAX,"icon moment bound");',
      'typedef struct { uint16_t width,height,ink; const uint64_t (*rows)[2]; } R94CoverageGlyph;',
      '#define R94_COVERAGE_SHA256 "'+COVERAGE_SHA+'"',
      '#define R94_COVERAGE_AUTHORITY_VERSION "'+auth['coverage_authority_version']+'"',
      '#define R94_SHOP_GLYPH_COUNT '+str(len(auth['shop_glyphs'])),
      '#define R94_MERCHANT_COUNT '+str(len(auth['merchant_icons']))]
    glyphs=[]
    for i,g in enumerate(auth['shop_glyphs']):
        name='r94_shop_glyph_'+str(i);w,h,ink=word_array(cover,name,g)
        glyphs.append('{%d,%d,%d,%s}'%(w,h,ink,name))
    cover.append('static const R94CoverageGlyph r94_shop_glyphs[] = {'+','.join(glyphs)+'};')
    merchants=[]
    for i,sp in enumerate(auth['merchant_icons']):merchants.append(icon_arrays(cover,'r94_merchant_'+str(i),sp))
    cover.append('static const R94BankIcon r94_merchants[] = {'+','.join(merchants)+'};');cover+=['#endif','']
    return '\n'.join(cover)


def main():
    p=argparse.ArgumentParser();p.add_argument('--coverage',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--check',action='store_true');args=p.parse_args()
    body=output(args.coverage);path=args.output/'NG2RingCoverage.h'
    if args.check:
        if path.read_bytes()!=body.encode():raise ValueError('generated_features_changed')
    else:path.write_text(body)
if __name__=='__main__':main()
