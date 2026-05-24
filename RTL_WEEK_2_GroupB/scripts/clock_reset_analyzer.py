import re, json, os


def analyze_clock_reset(preprocessed_sv, ir_path, protocol):
    with open(preprocessed_sv, encoding='utf-8', errors='ignore') as f:
        content = f.read()
    with open(ir_path) as f:
        ir = json.load(f)

    report = {
        'protocol': protocol.upper(),
        'clocks': [],
        'resets': [],
        'always_ff_blocks': [],
        'summary': {}
    }

    # ---- Detect clock signals ----
    for port in ir['ports']:
        if port['role'] == 'clock':
            usage = []
            if re.search(rf'posedge\s+{port["name"]}', content):
                usage.append('posedge in always_ff sensitivity')
            if re.search(rf'negedge\s+{port["name"]}', content):
                usage.append('negedge in always_ff sensitivity')
            report['clocks'].append({
                'name': port['name'],
                'direction': port['direction'],
                'usage': usage
            })

    # ---- Detect reset signals ----
    for port in ir['ports']:
        if port['role'] == 'reset':
            polarity = 'active_low' if port['name'].lower().endswith('n') else 'active_high'
            in_sensitivity = bool(re.search(
                rf'(?:posedge|negedge)\s+{port["name"]}', content))
            reset_value_match = re.findall(
                rf'if\s*\(\s*[!~]?\s*{port["name"]}\s*\)\s*begin(.*?)end',
                content, re.DOTALL)
            reset_assignments = []
            if reset_value_match:
                assigns = re.findall(r'(\w+)\s*<=\s*([^;]+);',
                                     reset_value_match[0])
                reset_assignments = [{'signal': a[0], 'reset_value': a[1].strip()}
                                     for a in assigns[:8]]

            report['resets'].append({
                'name': port['name'],
                'polarity': polarity,
                'type': 'asynchronous' if in_sensitivity else 'synchronous',
                'in_sensitivity_list': in_sensitivity,
                'sample_reset_values': reset_assignments
            })

    # ---- Parse always_ff blocks ----
    for m in re.finditer(
        r'(always(?:_ff)?)\s*(@\s*\(([^)]+)\))\s*begin(.*?)end',
        content, re.DOTALL):
        sensitivity = m.group(3).strip()
        body_snippet = m.group(4).strip()[:120]  # first 120 chars
        has_async_reset = bool(re.search(r'negedge\s+\w*rst|posedge\s+\w*rst',
                                         sensitivity, re.IGNORECASE))
        report['always_ff_blocks'].append({
            'sensitivity': sensitivity,
            'reset_type': 'asynchronous' if has_async_reset else 'synchronous',
            'body_preview': body_snippet
        })

    # ---- Summary ----
    reset_types = [r['type'] for r in report['resets']]
    report['summary'] = {
        'clock_count': len(report['clocks']),
        'reset_count': len(report['resets']),
        'reset_type': reset_types[0] if reset_types else 'unknown',
        'always_ff_block_count': len(report['always_ff_blocks'])
    }

    return report


def run_analyzer(preprocessed_sv, ir_path, out_json, protocol):
    report = analyze_clock_reset(preprocessed_sv, ir_path, protocol)
    os.makedirs(os.path.dirname(out_json), exist_ok=True)
    with open(out_json, 'w') as f:
        json.dump(report, f, indent=2)
    print(f'[{protocol.upper()}] Clocks: {report["summary"]["clock_count"]}, '
          f'Resets: {report["summary"]["reset_count"]}, '
          f'Type: {report["summary"]["reset_type"]}')


run_analyzer(
    'outputs/spi/spi_preprocessed.sv',
    'outputs/spi/spi_ir.json',
    'outputs/spi/spi_clock_reset_report.json',
    'spi'
)
run_analyzer(
    'outputs/ahb/ahb_preprocessed.sv',
    'outputs/ahb/ahb_ir.json',
    'outputs/ahb/ahb_clock_reset_report.json',
    'ahb'
)