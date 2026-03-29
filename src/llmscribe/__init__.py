from llmscribe.generate_griffe import build_parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)
