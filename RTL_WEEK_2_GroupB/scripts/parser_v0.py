import re, json, os


def parse_rtl(filepath, protocol):
    with open(filepath, encoding='utf-8', errors='ignore') as f:
        content = f.read()

    # ---- Module name ----
    mod_match = re.search(r'\bmodule\s+(\w+)\s*(?:#\s*\(|;|\()', content)
    module_name = mod_match.group(1) if mod_match else 'unknown'

    # ---- Parameters ----
    params = []
    for m in re.finditer(
        r'\b(?:parameter|localparam)\s+(?:logic\s+)?(?:\[[\d:]+\]\s+)?(\w+)\s*=\s*([^,;\)]+)', content):
        params.append({'name': m.group(1), 'value': m.group(2).strip()})

    # ---- Ports ----
    ports = []
    seen_ports = set()
    port_pat = re.compile(
        r'\b(input|output|inout)\s+(?:wire\s+|reg\s+|logic\s+)?'
        r'(?:signed\s+)?(?:\[(\d+)\s*:\s*(\d+)\]\s+)?(\w+)')
    for m in port_pat.finditer(content):
        direction = m.group(1)
        msb = int(m.group(2)) if m.group(2) else 0
        lsb = int(m.group(3)) if m.group(3) else 0
        width = msb - lsb + 1
        name = m.group(4)
        if name not in seen_ports and name not in SV_KEYWORDS_SMALL:
            seen_ports.add(name)
            ports.append({'name': name, 'direction': direction, 'width': width})

    # ---- Submodule instances ----
    instances = []
    for m in re.finditer(r'\b(\w+)\s+(\w+)\s*\(', content):
        mod_type = m.group(1)
        inst_name = m.group(2)
        # Skip keywords, port connections, etc.
        if mod_type in SV_KEYWORDS_SMALL or mod_type.startswith('H') is False and len(mod_type) < 3:
            continue
        if mod_type not in {module_name, 'begin', 'end', 'if', 'always', 'assign'}:
            instances.append({'module_type': mod_type, 'instance_name': inst_name})

    # ---- Always blocks (FSM candidates) ----
    always_blocks = []
    for m in re.finditer(
        r'(always(?:_ff|_comb|_latch)?)\s*(@\s*\([^)]+\))?\s*begin', content):
        sensitivity = m.group(2).strip() if m.group(2) else ''
        always_blocks.append({
            'type': m.group(1),
            'sensitivity': sensitivity,
            'is_fsm_candidate': 'posedge' in sensitivity or 'clk' in sensitivity
        })

    # ---- State names (common FSM state identifiers) ----
    state_keywords = ['IDLE', 'START', 'DATA', 'STOP', 'PARITY',
                      'ADDR', 'WRITE', 'READ', 'BURST', 'NONSEQ', 'SEQ', 'BUSY',
                      'WAIT', 'RESP', 'DONE', 'CMD', 'ACK', 'ERROR']
    found_states = [s for s in state_keywords if re.search(r'\b' + s + r'\b', content)]

    ast = {
        'protocol': protocol,
        'module_name': module_name,
        'parameters': params,
        'ports': ports,
        'submodule_instances': instances,
        'always_blocks': always_blocks,
        'detected_state_names': found_states
    }
    return ast


SV_KEYWORDS_SMALL = {
    'module', 'endmodule', 'input', 'output', 'logic', 'wire', 'reg',
    'always', 'assign', 'begin', 'end', 'if', 'else', 'case', 'endcase',
    'posedge', 'negedge', 'parameter', 'localparam', 'for', 'while'
}


def run_parser(input_sv, out_json, protocol):
    ast = parse_rtl(input_sv, protocol)
    os.makedirs(os.path.dirname(out_json), exist_ok=True)
    with open(out_json, 'w') as f:
        json.dump(ast, f, indent=2)
    print(f'[{protocol.upper()}] module={ast["module_name"]}, '
          f'{len(ast["ports"])} ports, '
          f'{len(ast["submodule_instances"])} instances, '
          f'states={ast["detected_state_names"]}')


run_parser('outputs/spi/spi_preprocessed.sv',
           'outputs/spi/spi_ast.json', 'spi')
run_parser('outputs/ahb/ahb_preprocessed.sv',
           'outputs/ahb/ahb_ast.json', 'ahb')