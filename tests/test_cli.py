from lastfm_converter import main


def test_main(capsys):
    main()
    assert capsys.readouterr().out == "Hello from lastfm-converter!\n"
