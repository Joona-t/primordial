# SPDX-License-Identifier: AGPL-3.0-or-later
"""Bounded lexer and recursive descent grammar; no host evaluation."""
import json
import re
from .model import Token, Type, Expr, Decl, Module, Pattern, fail

MAX_SOURCE=1048576
# Expression nesting bound: parser recursion and expression tree depth alike (design/compile-hardening.md §4).
# Fires before any host RecursionError on CPython 3.11 and 3.15 and keeps IR depth below the native checker's 512.
MAX_NESTING=256
# Type nesting bound, equal to the native checker's (verify.rs: "Type nesting exceeds128"). Parser.type_ applies it to
# annotations as they are parsed; check_type_nesting applies it to the type of every checked expression, so a type the
# checker infers (`[[[…]]]`, a generic call's result) is bounded the same way and check, run and compile agree.
MAX_TYPE_NESTING=128
KEYWORDS={'module','import','record','union','fn','task','effects','let','return','if','else','match','spawn','true','false','unit'}

def lex(source,module=''):
    try: raw=source.encode('utf-8')
    except UnicodeError: fail('E_ENCODING','Source must be UTF-8')
    if len(raw)>MAX_SOURCE: fail('E_LIMIT','Source exceeds 1 MiB')
    result=[];i=0;line=1;col=1
    while i<len(source):
        c=source[i]
        if c.isspace():
            if c=='\n':line+=1;col=1
            else:col+=1
            i+=1;continue
        if c=='#':
            end=source.find('\n',i);end=len(source) if end<0 else end
            col+=end-i;i=end;continue
        t=Token(c,c,line,col,module,i)
        if c=='"':
            try:
                val,n=json.JSONDecoder().raw_decode(source[i:]);val.encode('utf-8')
            except (ValueError,UnicodeError):fail('E_STRING','Invalid JSON string',t)
            result.append(Token('string',val,line,col,module,i))
        else:
            m=re.match(r'[A-Za-z_][A-Za-z_0-9]*|[0-9]+',source[i:])
            if m:
                val=m.group();n=len(val);kind='integer' if val[0].isdigit() else 'identifier'
                result.append(Token(kind,val,line,col,module,i))
            else:
                val=next((op for op in ['->','=>','::','..','==','!=','<=','>=','&&','||'] if source.startswith(op,i)),c)
                if val not in {'->','=>','::','..','==','!=','<=','>=','&&','||'} and c not in '{}[](),;:.=<>+-*/%!':fail('E_TOKEN',f'Unexpected character {c!r}',t)
                n=len(val);result.append(Token(val,val,line,col,module,i))
        i+=n;col+=n
        if len(result)>100000:fail('E_LIMIT','Too many source tokens',t)
    result.append(Token('eof','',line,col,module,i));return result

def check_nesting(body):
    """Reject an expression tree deeper than MAX_NESTING at the first node past the bound; a stack walk, no host recursion."""
    stack=[(body,1)]
    while stack:
        e,n=stack.pop()
        if n>MAX_NESTING:fail('E_LIMIT',f'Source nesting exceeds {MAX_NESTING}',e.token)
        for part in list(e.args)+(e.value if type(e.value) is list else []):
            for x in (part if type(part) is tuple else (part,)):
                if isinstance(x,Expr):stack.append((x,n+1))

def check_type_nesting(typ,token):
    """Reject a type nested deeper than MAX_TYPE_NESTING at the expression's token; a stack walk, no host recursion."""
    stack=[(typ,0)]
    while stack:
        t,n=stack.pop()
        if n>MAX_TYPE_NESTING:fail('E_LIMIT',f'Type nesting exceeds {MAX_TYPE_NESTING}',token)
        stack.extend((a,n+1) for a in t.args)

class Parser:
    def __init__(self,source,module=''):
        self.source=source;self.tokens=lex(source,module);self.i=0;self.depth=0;self.type_depth=0
        # Bracket roles by source offset for the formatter: 'generic' for type-argument `<`/`>`,
        # and what each `{` opens ('decl', 'record', 'match'; any other `{` is a block).
        self.layout=[]
    def peek(self, distance=0):
        # The final EOF token is a stable sentinel for any bounded lookahead.
        return self.tokens[min(self.i + distance, len(self.tokens) - 1)]
    @property
    def t(self):return self.peek()
    def is_(self,s):return self.t.kind!='string' and self.t.value==s
    def accept(self,s):
        if self.is_(s):t=self.t;self.i+=1;return t
        return None
    def take(self,s):
        t=self.accept(s)
        if not t:fail('E_PARSE',f'Expected {s!r}, found {self.t.value!r}',self.t)
        return t
    def ident(self):
        t=self.t
        if t.kind!='identifier' or t.value in KEYWORDS:fail('E_PARSE','Expected identifier',t)
        self.i+=1;return t
    def logical(self):
        s=self.ident().value
        while self.accept('.'):s+='.'+self.ident().value
        return s
    def effect(self):
        if self.t.kind == "identifier" and self.t.value == "task":
            self.i += 1; name = "task"
        else: name = self.ident().value
        self.take(".")
        if self.t.kind == "identifier" and self.t.value == "spawn":
            self.i += 1; rhs = "spawn"
        else: rhs = self.ident().value
        return name + "." + rhs
    def integer(self, token, negative=False):
        # One spelling per value: a literal is `0` or starts with a nonzero digit (as parse_i64 accepts).
        if len(token.value) > 1 and token.value[0] == "0": fail("E_PARSE", "Integer literal has a leading zero", token)
        if len(token.value) > 19: fail("E_OVERFLOW", "Integer literal outside I64", token)
        return -int(token.value) if negative else int(token.value)
    def qualified(self):
        name=self.ident().value
        j=self.i
        while j+1<len(self.tokens) and self.tokens[j].value=='.' and self.tokens[j+1].kind=='identifier':j+=2
        if self.tokens[j].value=='::':
            while self.i<j:self.take('.');name+='.'+self.ident().value
            self.take('::');name+='::'+self.ident().value
        return name
    def type_(self):
        if self.type_depth>MAX_TYPE_NESTING:fail('E_LIMIT',f'Type nesting exceeds {MAX_TYPE_NESTING}',self.t)
        self.type_depth+=1;n=self.qualified();args=self.typeargs() if self.is_('<') else ();self.type_depth-=1
        return Type(n,args)
    def typeargs(self):
        self.layout.append((self.take('<').offset,'generic'));args=[self.type_()]
        while self.accept(','):args.append(self.type_())
        if self.is_('>='):
            t=self.t
            self.tokens[self.i:self.i+1]=[Token('>','>',t.line,t.column,t.module,t.offset),Token('=','=',t.line,t.column+1,t.module,t.offset+1)]
        self.layout.append((self.t.offset,'generic'));self.take('>');return tuple(args)
    def params(self):
        opened=self.accept('<')
        if not opened:return ()
        self.layout.append((opened.offset,'generic'))
        xs=[self.ident().value]
        while self.accept(','):xs.append(self.ident().value)
        self.layout.append((self.t.offset,'generic'));self.take('>')
        if len(set(xs))!=len(xs):fail('E_DUPLICATE','Duplicate type parameter',self.t)
        return tuple(xs)
    def parse(self):
        self.take('module');name=self.logical();self.take(';');imports=[];decls=[]
        # Keep source module in every span regardless of host filename.
        self.tokens=[Token(t.kind,t.value,t.line,t.column,name,t.offset) for t in self.tokens]
        while self.accept('import'):
            imports.append(self.logical());self.take(';')
        if len(set(imports))!=len(imports):fail('E_IMPORT','Duplicate import',self.t)
        while self.t.kind!='eof':decls.append(self.declaration())
        return Module(name,imports,decls,self.source)
    def declaration(self):
        token=self.t;kind=self.t.value
        if kind not in {'record','union','fn','task'}:fail('E_PARSE','Expected declaration',token)
        self.i+=1;name=self.ident().value;ps=self.params();members=[]
        # Comma-separated lists have one spelling: no trailing comma at any site.
        if kind in {'record','union'}:
            self.layout.append((self.take('{').offset,'decl'))
            if not self.is_('}'):
                members.append(self.member(kind))
                while self.accept(','):members.append(self.member(kind))
            self.take('}')
            return Decl(kind,name,ps,members,token,module=token.module)
        self.take('(')
        if not self.is_(')'):
            members.append(self.param())
            while self.accept(','):members.append(self.param())
        self.take(')');self.take('->');ret=self.type_();effects=[]
        if kind=='task':
            self.take('effects');self.take('[')
            if not self.is_(']'):
                effects.append(self.effect())
                while self.accept(','):effects.append(self.effect())
            self.take(']')
        if len(set(effects))!=len(effects):fail('E_EFFECT_DUPLICATE','Duplicate effect',token)
        body=self.block();check_nesting(body)
        return Decl(kind,name,ps,members,token,ret,frozenset(effects),body,token.module)
    def member(self,kind):
        m=self.ident()
        if kind=='record':self.take(':');return (m.value,self.type_())
        v=[]
        if self.accept('('):
            if not self.is_(')'):
                v.append(self.type_())
                while self.accept(','):v.append(self.type_())
            self.take(')')
        return (m.value,tuple(v))
    def param(self):
        n=self.ident();self.take(':');return (n.value,self.type_())
    def arm(self):
        pat=self.pattern();self.take('=>');return (pat,self.block() if self.is_('{') else self.expr())
    def block(self):
        t=self.take('{');lets=[]
        while self.accept('let'):
            n=self.ident();typ=self.type_() if self.accept(':') else None
            self.take('=');e=self.expr();self.take(';');lets.append((n.value,typ,e,n))
        self.take('return');ret=self.expr();self.take(';');self.take('}')
        return Expr('block',lets,[ret],t)
    def expr(self,minprec=0):
        t=self.t;self.depth+=1
        if self.depth>MAX_NESTING:fail('E_LIMIT',f'Source nesting exceeds {MAX_NESTING}',t)
        if self.accept('if'):
            cond=self.expr();yes=self.block();self.take('else');no=self.block();left=Expr('if',None,[cond,yes,no],t)
        elif self.accept('match'):
            val=self.expr();self.layout.append((self.take('{').offset,'match'));arms=[]
            if not self.is_('}'):
                arms.append(self.arm())
                while self.accept(','):arms.append(self.arm())
            self.take('}');left=Expr('match',arms,[val],t)
        elif self.accept('spawn'):
            scope=None
            if self.accept('('):
                scope=self.expr();self.take(')')
            name=self.qualified();tas=self.typeargs() if self.is_('<') else ()
            self.take('(');args=[]
            if not self.is_(')'):
                args.append(self.expr())
                while self.accept(','):args.append(self.expr())
            self.take(')')
            children=([scope] if scope is not None else [])+args
            left=Expr('spawn',(name,tas,scope is not None),children,t)
        elif self.accept('-'):
            if self.t.kind=='integer':
                n=self.t;self.i+=1;left=Expr('literal',self.integer(n, True),[],t)
            else:left=Expr('unary','-',[self.expr(7)],t)
        elif self.accept('!'):left=Expr('unary','!',[self.expr(7)],t)
        elif self.accept('('):left=self.expr();self.take(')')
        elif t.kind=='integer':self.i+=1;left=Expr('literal',self.integer(t),[],t)
        elif t.kind=='string':self.i+=1;left=Expr('literal',t.value,[],t)
        elif t.value in {'true','false','unit'}:
            self.i+=1;left=Expr('literal',{'true':True,'false':False,'unit':None}[t.value],[],t)
        elif self.accept('['):
            xs=[]
            if not self.is_(']'):
                xs.append(self.expr())
                while self.accept(','):xs.append(self.expr())
            self.take(']');left=Expr('list',None,xs,t)
        elif t.kind=='identifier':
            name=self.qualified();tas=()
            if self.is_('<'):
                saved=self.i;saved_tokens=self.tokens[:];saved_type_depth=self.type_depth;saved_layout=len(self.layout)
                try:
                    tas=self.typeargs()
                    if not (self.is_('(') or self.is_('{')):self.i=saved;self.tokens=saved_tokens;tas=();del self.layout[saved_layout:]
                except Exception as exc:
                    from ..frontend import Diagnostic
                    if not isinstance(exc,Diagnostic):raise
                    # A type-argument list deeper than the bound is the bound's refusal, not a comparison that failed to
                    # parse as type arguments: no `<`-chain of 129 nested type names is an expression (compile_hardening_revalidation_r3).
                    if exc.code=='E_LIMIT':raise
                    self.i=saved;self.tokens=saved_tokens;self.type_depth=saved_type_depth;tas=();del self.layout[saved_layout:]
            if self.accept('('):
                args=[]
                if not self.is_(')'):
                    args.append(self.expr())
                    while self.accept(','):args.append(self.expr())
                self.take(')');left=Expr('call',(name,tas),args,t)
            elif self.is_('{') and (self.peek(1).value == '}' or self.peek(2).value == ':'):
                self.layout.append((self.take('{').offset,'record'));fields=[]
                if not self.is_('}'):
                    fields.append(self.field())
                    while self.accept(','):fields.append(self.field())
                self.take('}');left=Expr('record',(name,tas),fields,t)
            else:left=Expr('name',name,[],t)
        else:fail('E_PARSE','Expected expression',t)
        while True:
            if self.accept('.'):
                left=Expr('field',self.ident().value,[left],t);continue
            if self.accept('['):
                idx=self.expr();self.take(']');left=Expr('index',None,[left,idx],t);continue
            prec={'||':1,'&&':2,'==':3,'!=':3,'<':4,'>':4,'<=':4,'>=':4,'+':5,'-':5,'*':6,'/':6,'%':6}.get(self.t.value,-1)
            if prec<minprec:break
            op=self.t;self.i+=1;right=self.expr(prec+1);left=Expr('binary',op.value,[left,right],op)
        self.depth-=1;return left
    def field(self):
        n=self.ident().value;self.take(':');return (n,self.expr())
    def pattern(self):
        t=self.t
        if self.accept('['):
            if self.accept(']'):return Pattern('list','nil',(),t)
            h=self.ident().value;self.take(',');self.take('..');tail=self.ident().value;self.take(']');return Pattern('list','cons',(h,tail),t)
        if self.accept('true'):return Pattern('bool','true',(),t)
        if self.accept('false'):return Pattern('bool','false',(),t)
        name=self.qualified();xs=[]
        self.take('(')
        if not self.is_(')'):
            xs.append(self.ident().value)
            while self.accept(','):xs.append(self.ident().value)
        self.take(')');return Pattern('constructor',name,tuple(xs),t)

def parse(source,module=''):
    try:return Parser(source,module).parse()
    except RecursionError:fail('E_LIMIT','Source nesting exceeds parser limit')
