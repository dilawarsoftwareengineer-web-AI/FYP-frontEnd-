export const COLOR_MODE_KEY = "vb.theme";

/** Runs in <head> before the first paint, so a stored choice never flashes the other theme. */
export const COLOR_MODE_SCRIPT = `try{var t=localStorage.getItem("${COLOR_MODE_KEY}");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch(e){}`;
