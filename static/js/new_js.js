
function moveFeatured(direction) {

    const track = document.getElementById('featuredTrack');

    if (!track) return;

    const card = track.querySelector('.featured-item');

    if (!card) return;

    const gap = 15;
    const moveAmount = card.offsetWidth + gap;

    track.scrollBy({
        left: direction * moveAmount,
        behavior: 'smooth'
    });

}
