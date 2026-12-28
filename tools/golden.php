<?php
/*
  Random words and texts with what PHP's strtr answers, for php_test.bx. One
  case on each line, tabs between: the words with | between them, the text,
  strtr(text, [word 0 => "<0>", word 1 => "<1>"...]), and str_ireplace of the
  first word by "*".

    php tools/golden.php | gzip -9n > tests/data/php.txt.gz
*/
mt_srand(1642);
$letters = [
    ['a', 'b'],
    ['a', 'b', 'c', 'A', 'B', 'C'],
    ['a', 'é', 'É', ' ', '-', 'b'],
    ['a', 'a', 'a', 'a', 'a', 'a', 'a', 'b'],
];

function piece(array $from, int $longest): string
{
    $out = '';
    for ($i = mt_rand(1, $longest); $i > 0; $i--) {
        $out .= $from[mt_rand(0, count($from) - 1)];
    }
    return $out;
}

for ($case = 0; $case < 500; $case++) {
    $from = $letters[mt_rand(0, 3)];
    $longest = mt_rand(1, 8);
    $words = [];
    for ($i = mt_rand(1, 7); $i > 0; $i--) {
        $words[] = piece($from, $longest);
    }
    $words = array_values(array_unique($words));
    $text = piece($from, 60);
    $pairs = [];
    foreach ($words as $i => $word) {
        $pairs[$word] = "<$i>";
    }
    echo implode("\t", [implode('|', $words), $text, strtr($text, $pairs), str_ireplace($words[0], '*', $text)]), "\n";
}
