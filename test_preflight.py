import csv,io,json,os,subprocess,sys,tempfile
from pathlib import Path
SCRIPT=Path(__file__).resolve().parent/'scripts'/'preflight.py'
pass_count=0
def invoke(root,name="data.csv",id_column="id",numeric=("amount",)):
    args=[sys.executable,str(SCRIPT),name,"--id-column",id_column]
    for n in numeric:args+=["--numeric-column",n]
    p=subprocess.run(args,cwd=root,capture_output=True,text=True,timeout=5)
    return p.returncode,json.loads(p.stdout),p.stdout
def case(label,raw,expected,codes=(),numeric=("amount",),id_column="id",check=None):
    global pass_count
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); (root/"data.csv").write_bytes(raw if isinstance(raw,bytes) else raw.encode())
        rc,a,out=invoke(root,id_column=id_column,numeric=numeric)
        assert rc==expected,(label,rc,a)
        actual={i["code"] for i in a.get("issues",[])}
        assert actual==set(codes),(label,actual)
        assert a["limitations"]["numeric_claim_arithmetic"]=="NOT_CHECKED"
        if check: check(a,out)
        pass_count+=1
def row(value):
    f=io.StringIO();w=csv.writer(f);w.writerow(["id","amount"]);w.writerow(["R1",value]);return f.getvalue()
def assert_absent(out, values):
    assert all(v not in out and json.dumps(v,ensure_ascii=True)[1:-1] not in out for v in values)
case("valid ASCII","id,amount\nA,0\nB,-12.5\nC,+1\n",0)
case("valid native labels","id,amount,label\nA,2.5,茶\nB,4.00,عسل\nC,0,café\n",0,check=lambda a,o:assert_absent(o,["茶","عسل","café"]))
case("Unicode header","编号,amount\nA,1\n",1,["header_not_ascii_identifier"],id_column="编号")
case("Unicode numeric header","id,金額\nA,1\n",1,["header_not_ascii_identifier"],numeric=("金額",))
case("native ID","id,amount\n茶,1\n",1,["invalid_id"])
case("duplicate ID","id,amount\nA,1\nA,2\n",1,["duplicate_id"])
case("blank ID","id,amount\n,1\n",1,["invalid_id"])
case("duplicate numeric header","id,amount,amount\nA,1,2\n",1,["duplicate_header","numeric_column_missing_or_ambiguous"])
case("duplicate ID header","id,id,amount\nA,B,1\n",1,["duplicate_header","id_column_missing_or_ambiguous"])
case("blank header","id,,amount\nA,x,1\n",1,["empty_header"])
case("missing numeric","id,value\nA,1\n",1,["numeric_column_missing_or_ambiguous"])
case("missing ID","key,amount\nA,1\n",1,["id_column_missing_or_ambiguous"])
case("wide row","id,amount\nA,1,2\n",1,["row_width_mismatch"])
case("narrow row","id,amount\nA\n",1,["row_width_mismatch"])
case("unquoted decimal comma","id,amount\nA,8,25\n",1,["row_width_mismatch"])
for value,code in [
    ("8,25","numeric_locale_or_grouping"),("1,234","numeric_locale_or_grouping"),
    ("1\u202f234","numeric_locale_or_grouping"),("١٢٫٥","numeric_unicode_digits_or_sign"),
    ("１２","numeric_unicode_digits_or_sign"),("−12","numeric_unicode_digits_or_sign"),
    ("£12","numeric_embedded_currency_or_percent"),("12%","numeric_embedded_currency_or_percent"),
    ("1e3","numeric_exponent"),("01","numeric_leading_zero"),(" 12 ","numeric_whitespace"),
    ("","numeric_blank"),("NaN","numeric_other_format"),("Infinity","numeric_other_format"),
    ("(12)","numeric_other_format"),("7"*41,"numeric_too_long"),("12.3.4","numeric_other_format")
]:case(f"numeric {code} {value}",row(value),1,[code],check=lambda a,o,v=value:assert_absent(o,[v]) if v in ["£12","NaN","Infinity","12.3.4"] else None)
case("UTF8 BOM",b"\xef\xbb\xbfid,amount\nA,1\n",1,["utf8_bom"])
case("invalid UTF8",b"id,amount\nA,\xff\n",2)
case("empty file",b"",2)
case("no data rows","id,amount\n",1,["no_data_records"])
case("malformed CSV",'id,amount\nA,"unterminated\n',2)
case("quoted newline native text",'id,amount,label\nA,1,"a\nb"\n',0)
case("NUL byte",b"id,amount,label\nA,1,x\x00y\n",1,["nul_byte"])
case("oversize file",b"x"*2_000_001,2)
case("overlarge field","id,amount,label\nA,1,"+"x"*131073+"\n",2)
case("too many columns",",".join(["id","amount"]+["col"+str(i) for i in range(99)])+"\n",2)
case("too many rows","id,amount\n"+"".join(f"R{i},1\n" for i in range(20001)),2)
case("multiple numeric columns","id,a,b\nA,1,2\n",0,numeric=("a","b"))
case("one of multiple invalid","id,a,b\nA,1,abc\n",1,["numeric_other_format"],numeric=("a","b"))
case("duplicate flags","id,a\nA,1\n",2,numeric=("a","a"))
case("ID marked numeric","id,a\nA,1\n",2,numeric=("id",))
def samples(a,out):
    assert a["issues"][0]["occurrences"]==10 and len(a["issues"][0]["samples"])==5
case("bounded issue samples","id,amount\n"+"".join(f"R{i},x\n" for i in range(10)),1,["numeric_other_format"],check=samples)
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp); (root/"data.csv").write_text("id,amount\nA,1\n")
    (root/"symlink.csv").symlink_to(root/"data.csv")
    (root/"directory.csv").mkdir()
    os.mkfifo(root/"pipe.csv")
    for label in ["../data.csv",str(root/"data.csv"),"symlink.csv","directory.csv","pipe.csv","missing.csv"]:
        rc,a,_=invoke(root,label)
        assert rc==2,(label,rc,a)
        pass_count+=1
print(f"{pass_count} CLI scenarios PASS (expected statuses and issue codes; includes positive, negative, resource and path tests)")
