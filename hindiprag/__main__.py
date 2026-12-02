"""Run with python -m hindiprag; raw drafts are never treated as labeled releases."""
import argparse
import json
from .experiment import train, evaluate


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    t = sub.add_parser('train', help='Fit on train, select on validation, save models; do not evaluate test.')
    t.add_argument('--release', required=True); t.add_argument('--output', required=True)
    t.add_argument('--config', default='configs/ranking.json')
    e = sub.add_parser('evaluate', help='Evaluate saved, selected models on held-out test families.')
    e.add_argument('--release', required=True); e.add_argument('--run', required=True); e.add_argument('--output', required=True)
    g = sub.add_parser('generate', help='Generate checkpointed Qwen pools (optional inference dependencies).')
    g.add_argument('--release', required=True); g.add_argument('--output', required=True)
    g.add_argument('--revision', required=True); g.add_argument('--device', choices=['cpu','cuda'], default='cpu')
    g.add_argument('--families', type=int); g.add_argument('--pilot', action='store_true')
    r = sub.add_parser('rerank', help='Select B0/M1/M2 responses from identical completed test pools.')
    r.add_argument('--release', required=True); r.add_argument('--run', required=True)
    r.add_argument('--cache', required=True); r.add_argument('--output', required=True)
    b = sub.add_parser('prepare-ratings', help='Prepare two blinded generation-rating packets outside the repository.')
    b.add_argument('--selections', required=True); b.add_argument('--output', required=True)
    a = sub.add_parser('analyze-ratings', help='Analyze completed genuine generation ratings.')
    a.add_argument('--map', required=True); a.add_argument('--reviewer1', required=True)
    a.add_argument('--reviewer2', required=True); a.add_argument('--output', required=True)
    a.add_argument('--bootstrap-samples', type=int, default=10000)
    w = sub.add_parser('weak-poc', help='Run a separate synthetic A/B rule-based proof of concept; no human labels.')
    w.add_argument('--output', required=True); w.add_argument('--config', default='configs/ranking.json')
    h = sub.add_parser('pilot-human', help='Exploratory single-reviewer three-candidate pilot analysis.')
    h.add_argument('--preferences', required=True); h.add_argument('--ratings', required=True)
    h.add_argument('--output', required=True); h.add_argument('--config', default='configs/pilot.json')
    j = sub.add_parser('judge-pilot', help='Run blinded AI judge screening against the human pilot.')
    j.add_argument('--config', default='configs/judge.json'); j.add_argument('--output', required=True)
    j = sub.add_parser('judge-expand', help='Expand model labels only after pilot screening passes.')
    j.add_argument('--pilot', required=True); j.add_argument('--output', required=True)
    j = sub.add_parser('judge-experiment', help='Train/evaluate only against separately labeled automated judgments.')
    j.add_argument('--labels', required=True); j.add_argument('--output', required=True)
    j.add_argument('--config', default='configs/ranking.json')
    args = p.parse_args()
    try:
        if args.command == 'judge-experiment':
            from .model_judged import run
            result = run(args.labels, args.output, args.config)
        elif args.command == 'judge-pilot':
            from .judge import pilot
            result = pilot(args.config,args.output)
        elif args.command == 'judge-expand':
            from .judge import expand
            result = expand(args.pilot,args.output)
        elif args.command == 'pilot-human':
            from .pilot import run
            result = run(args.preferences, args.ratings, args.output, args.config)
        elif args.command == 'weak-poc':
            from .weak import run
            result = run(args.output, args.config)
        elif args.command == 'train':
            result = train(args.release, args.output, args.config)
        elif args.command == 'evaluate':
            result = evaluate(args.release, args.run, args.output)
        elif args.command == 'generate':
            from .generation import generate
            result = generate(args.release, args.output, args.revision, args.device, args.families, args.pilot)
        elif args.command == 'rerank':
            from .generation import rerank
            result = rerank(args.release, args.run, args.cache, args.output)
        elif args.command == 'prepare-ratings':
            from .ratings import prepare
            result = prepare(args.selections, args.output)
        elif args.command == 'analyze-ratings':
            from .ratings import analyze
            result = analyze(args.map, args.reviewer1, args.reviewer2, args.output, args.bootstrap_samples)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        p.exit(2, f'ERROR: {exc}\n')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
