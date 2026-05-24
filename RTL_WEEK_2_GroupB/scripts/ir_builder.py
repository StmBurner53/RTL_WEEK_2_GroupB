import json, os
from datetime import datetime


def classify_port_role(name, direction, width):
    n = name.lower()
    if any(x in n for x in ['clk', 'clock', 'sck']):
        return 'clock'
    if any(x in n for x in ['rst', 'reset', 'resetn', 'rstn']):
        return 'reset'
    if any(x in n for x in ['addr', 'haddr']):
        return 'address'
    if any(x in n for x in ['wdata', 'rdata', 'hwdata', 'hrdata',
                              'mosi', 'miso', 'data_in', 'data_out']):
        return 'data'
    if any(x in n for x in ['write', 'hwrite', 'read', 'trans', 'htrans',
                              'burst', 'hburst', 'size', 'hsize',
                              'start', 'cs', 'sel', 'hsel', 'prot']):
        return 'control'
    if any(x in n for x in ['ready', 'hready', 'valid', 'resp', 'hresp',
                              'busy', 'done', 'ack', 'err']):
        return 'status'
    return 'data'  # default


def build_ir(ast_path, protocol):
    with open(ast_path) as f:
        ast = json.load(f)

    # Enrich ports with roles
    enriched_ports = []
    clock_signals = []
    reset_signals = []

    for port in ast['ports']:
        role = classify_port_role(port['name'], port['direction'], port['width'])
        entry = dict(port, role=role)

        # Extra metadata for clocks and resets
        if role == 'clock':
            clock_signals.append(port['name'])
        if role == 'reset':
            reset_signals.append(port['name'])
            entry['polarity'] = 'active_low' if port['name'].endswith('n') or \
                                                 port['name'].endswith('N') else 'active_high'

        enriched_ports.append(entry)

    # Classify datapath signals (shift regs, counters)
    datapath_hints = []
    proto = protocol.upper()
    if proto == 'SPI':
        datapath_hints = ['tx_shift_reg', 'rx_shift_reg', 'bit_cnt',
                          'cmd_reg', 'addr_reg', 'data_reg']
    elif proto == 'AHB':
        datapath_hints = ['haddr_reg', 'hwdata_reg', 'hrdata_reg',
                          'burst_cnt', 'beat_cnt', 'state_reg']

    # Determine FSM info
    fsm_info = {}
    states = ast.get('detected_state_names', [])
    if proto == 'SPI':
        fsm_info = {
            'master': [s for s in ['IDLE', 'START', 'DATA', 'STOP'] if s in states],
            'slave':  [s for s in ['IDLE', 'START', 'DATA', 'STOP'] if s in states]
        }
    elif proto == 'AHB':
        fsm_info = {
            'master': [s for s in ['IDLE', 'BUSY', 'NONSEQ', 'SEQ'] if s in states]
        }

    # Submodule names
    submodule_names = list({i['module_type'] for i in ast.get('submodule_instances', [])})

    ir = {
        'schema_version': '0.1',
        'protocol': proto,
        'generated_by': 'ir_builder.py',
        'generated_at': datetime.utcnow().isoformat() + 'Z',
        'top_module': ast['module_name'],
        'submodules': submodule_names,
        'parameters': ast.get('parameters', []),
        'ports': enriched_ports,
        'fsm': fsm_info,
        'datapath': datapath_hints,
        'reset': {
            'signals': reset_signals,
            'polarity': 'active_low' if any(
                s.endswith('n') or s.endswith('N') for s in reset_signals
            ) else 'active_high'
        },
        'clocks': clock_signals
    }
    return ir


def run_ir_builder(ast_path, out_json, protocol):
    ir = build_ir(ast_path, protocol)
    os.makedirs(os.path.dirname(out_json), exist_ok=True)
    with open(out_json, 'w') as f:
        json.dump(ir, f, indent=2)
    print(f'[{protocol.upper()}] IR built. '
          f'top={ir["top_module"]}, '
          f'ports={len(ir["ports"])}, '
          f'clocks={ir["clocks"]}, '
          f'resets={ir["reset"]["signals"]}')


run_ir_builder('outputs/spi/spi_ast.json',
               'outputs/spi/spi_ir.json', 'spi')
run_ir_builder('outputs/ahb/ahb_ast.json',
               'outputs/ahb/ahb_ir.json', 'ahb')