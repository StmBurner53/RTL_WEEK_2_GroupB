import re, json, os

SV_KEYWORDS = {
    'module', 'endmodule', 'input', 'output', 'inout', 'logic', 'wire',
    'reg', 'always', 'always_ff', 'always_comb', 'always_latch',
    'assign', 'parameter', 'localparam', 'begin', 'end', 'if', 'else',
    'case', 'casez', 'casex', 'endcase', 'posedge', 'negedge', 'or',
    'and', 'not', 'initial', 'task', 'endtask', 'function', 'endfunction',
    'for', 'while', 'repeat', 'forever', 'typedef', 'enum', 'struct',
    'interface', 'endinterface', 'modport', 'import', 'package',
    'endpackage', 'generate', 'endgenerate', 'genvar'
}

TOKEN_PATTERNS = [
    ('BLOCK_COMMENT',   r'/\*.*?\*/'),
    ('LINE_COMMENT',    r'//[^\n]*'),
    ('DIRECTIVE',       r'`\w+(?:\s+"[^"]*")?'),
    ('STRING',          r'"[^"]*"'),
    ('NUMBER_BASED',    r"\d+'[sbBdDhHoO][0-9a-fA-FxXzZ_?]+"),
    ('NUMBER_REAL',     r'\d+\.\d+'),
    ('NUMBER_INT',      r'\d+'),
    ('IDENTIFIER',      r'[a-zA-Z_]\w*'),
    ('OPERATOR',        r'[=<>!&|^~+\-*/%@#]+'),
    ('PUNCT',           r'[{}()\[\];:,.\$]'),
    ('WHITESPACE',      r'[ \t\r]+'),
    ('NEWLINE',         r'\n'),
]

COMBINED = '|'.join(f'(?P<{name}>{pat})' for name, pat in TOKEN_PATTERNS)


def tokenize_file(filepath):
    with open(filepath, encoding='utf-8', errors='ignore') as f:
        content = f.read()

    tokens = []
    line_num = 1

    for mo in re.finditer(COMBINED, content, re.DOTALL):
        kind = mo.lastgroup
        value = mo.group()

        if kind == 'NEWLINE':
            line_num += 1
            continue
        if kind in ('WHITESPACE', 'LINE_COMMENT', 'BLOCK_COMMENT'):
            line_num += value.count('\n')
            continue

        # Promote identifiers that are keywords
        if kind == 'IDENTIFIER' and value in SV_KEYWORDS:
            kind = 'KEYWORD'

        tokens.append({'type': kind, 'value': value, 'line': line_num})

    return tokens


def run_lexer(input_sv, out_json, protocol):
    tokens = tokenize_file(input_sv)
    os.makedirs(os.path.dirname(out_json), exist_ok=True)
    with open(out_json, 'w') as f:
        json.dump({'protocol': protocol, 'total_tokens': len(tokens),
                   'tokens': tokens}, f, indent=2)
    # Quick summary
    from collections import Counter
    counts = Counter(t['type'] for t in tokens)
    print(f'[{protocol.upper()}] {len(tokens)} tokens:',
          ', '.join(f'{k}={v}' for k, v in counts.most_common(6)))


run_lexer('outputs/spi/spi_preprocessed.sv',
          'outputs/spi/spi_token_stream.json', 'spi')

run_lexer('outputs/ahb/ahb_preprocessed.sv',
          'outputs/ahb/ahb_token_stream.json', 'ahb')